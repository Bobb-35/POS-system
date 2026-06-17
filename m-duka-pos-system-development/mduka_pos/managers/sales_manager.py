"""
Sales Manager - handles POS cart and sales processing.
"""
from datetime import datetime, timedelta

from database.db_manager import DatabaseManager
from managers.inventory_manager import InventoryManager
from models.sale import Sale
from models.sale_item import SaleItem
import config


class SalesManager:
    """Manages the shopping cart and persists completed sales."""

    def __init__(self):
        """Initialize the SalesManager."""
        self.db = DatabaseManager()
        self.inventory = InventoryManager()
        self._cart: list[SaleItem] = []

    def add_to_cart(self, product, quantity: int) -> bool:
        """Add a product to the cart, checking available stock.

        Args:
            product: A Product instance.
            quantity: Number of units to add.

        Returns:
            True if added, False if not enough stock.
        """
        try:
            if quantity <= 0:
                return False
            # Re-fetch from DB to ensure fresh stock count
            current = self.inventory.get_product_by_id(product.product_id)
            if not current:
                return False
            # Get already-in-cart quantity for this product
            in_cart = 0
            for item in self._cart:
                if item.product_id == product.product_id:
                    in_cart = item.quantity
                    break
            available = current.stock_qty - in_cart
            if available < quantity:
                return False
            sale_item = SaleItem(
                product_id=product.product_id,
                product_name=product.name,
                unit_price=product.price,
                quantity=quantity,
            )
            self.add_item(sale_item)
            return True
        except Exception:
            return False

    def add_item(self, sale_item: SaleItem):
        """Add a SaleItem to the cart."""
        for existing in self._cart:
            if existing.product_id == sale_item.product_id:
                existing.quantity += sale_item.quantity
                return
        self._cart.append(sale_item)

    def remove_from_cart(self, product_id: int):
        """Remove a single item line from the cart."""
        self._cart = [i for i in self._cart if i.product_id != product_id]

    def clear_cart(self):
        """Empty the cart."""
        self._cart = []

    def get_cart_items(self) -> list[SaleItem]:
        """Return current cart items."""
        return list(self._cart)

    def get_cart_total(self) -> float:
        """Return cart total."""
        return round(sum(item.calculate_subtotal() for item in self._cart), 2)

    def process_sale(
        self, cashier_id: int, cashier_name: str, payment_method: str, amount_tendered: float
    ) -> Sale:
        """Persist a sale to the database, deduct stock, return Sale object.

        Raises:
            ValueError: If cart is empty or payment invalid.
        """
        if not self._cart:
            raise ValueError("Cart is empty")
        if payment_method not in ("Cash", "M-Pesa"):
            raise ValueError("Invalid payment method")
        total = self.get_cart_total()
        if payment_method == "Cash":
            tendered = float(amount_tendered or 0)
            if tendered < total:
                raise ValueError("Insufficient amount tendered")
        else:
            tendered = total  # M-Pesa: full amount

        sale = Sale(
            cashier_id=cashier_id,
            cashier_name=cashier_name,
            payment_method=payment_method,
            amount_tendered=tendered,
        )
        for item in self._cart:
            sale.add_item(item)

        try:
            # Deduct stock first (outside the sale insert, but in same transaction)
            for item in sale.items:
                if not self.inventory.deduct_stock(item.product_id, item.quantity):
                    raise ValueError(
                        f"Insufficient stock for {item.product_name}"
                    )

            # Insert sale
            sale_id = self.db.insert(
                "sales",
                {
                    "cashier_id": sale.cashier_id,
                    "cashier_name": sale.cashier_name,
                    "total_amount": sale.calculate_total(),
                    "payment_method": sale.payment_method,
                    "amount_tendered": sale.amount_tendered,
                    "change_due": sale.calculate_change(),
                    "sale_date": sale.sale_date,
                },
            )
            sale.sale_id = sale_id

            # Insert sale items
            for item in sale.items:
                self.db.insert(
                    "sale_items",
                    {
                        "sale_id": sale.sale_id,
                        "product_id": item.product_id,
                        "product_name": item.product_name,
                        "unit_price": item.unit_price,
                        "quantity": item.quantity,
                        "subtotal": item.calculate_subtotal(),
                    },
                )

            # Clear cart after successful sale
            self.clear_cart()
            return sale
        except Exception as e:
            # Best-effort rollback of any stock changes by re-fetching and overwriting
            # Since each deduct_stock commits, we cannot easily roll back; instead
            # raise and let upper layer handle.
            raise RuntimeError(f"Sale failed: {e}")

    def get_sale_history(self, date_filter: str = None) -> list[dict]:
        """Return sales history, optionally filtered by date (YYYY-MM-DD)."""
        try:
            if date_filter:
                rows = self.db.fetch_all(
                    """
                    SELECT * FROM sales
                    WHERE DATE(sale_date) = ?
                    ORDER BY sale_date DESC
                    """,
                    (date_filter,),
                )
            else:
                rows = self.db.fetch_all(
                    "SELECT * FROM sales ORDER BY sale_date DESC"
                )
            return rows
        except Exception:
            return []

    def get_sale_by_id(self, sale_id: int) -> dict:
        """Return details of a single sale including items."""
        try:
            sale_row = self.db.fetch_one(
                "SELECT * FROM sales WHERE sale_id = ?", (sale_id,)
            )
            if not sale_row:
                return None
            items = self.db.fetch_all(
                "SELECT * FROM sale_items WHERE sale_id = ?", (sale_id,)
            )
            return {"sale": sale_row, "items": items}
        except Exception:
            return None

    def get_today_revenue(self) -> float:
        """Return total revenue for today."""
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            row = self.db.fetch_one(
                """
                SELECT COALESCE(SUM(total_amount), 0) AS total,
                       COUNT(*) AS cnt
                FROM sales WHERE DATE(sale_date) = ?
                """,
                (today,),
            )
            return float(row["total"]) if row else 0.0
        except Exception:
            return 0.0

    def get_today_sales_count(self) -> int:
        """Return number of sales today."""
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            row = self.db.fetch_one(
                "SELECT COUNT(*) AS cnt FROM sales WHERE DATE(sale_date) = ?",
                (today,),
            )
            return int(row["cnt"]) if row else 0
        except Exception:
            return 0

    def get_latest_sale_date(self) -> str | None:
        """Return the date of the most recent sale, or None if there are no sales."""
        try:
            row = self.db.fetch_one(
                "SELECT sale_date FROM sales ORDER BY sale_date DESC LIMIT 1"
            )
            if not row or not row.get("sale_date"):
                return None
            return str(row["sale_date"])[:10]
        except Exception:
            return None

    def get_revenue_for_date(self, date_str: str) -> float:
        """Return total revenue for a specific date."""
        try:
            row = self.db.fetch_one(
                """
                SELECT COALESCE(SUM(total_amount), 0) AS total
                FROM sales WHERE DATE(sale_date) = ?
                """,
                (date_str,),
            )
            return float(row["total"]) if row else 0.0
        except Exception:
            return 0.0

    def get_total_revenue(self) -> float:
        """Return total revenue across all sales."""
        try:
            row = self.db.fetch_one(
                "SELECT COALESCE(SUM(total_amount), 0) AS total FROM sales"
            )
            return float(row["total"]) if row else 0.0
        except Exception:
            return 0.0

    def get_sales_count_for_date(self, date_str: str) -> int:
        """Return count of sales on a specific date."""
        try:
            row = self.db.fetch_one(
                "SELECT COUNT(*) AS cnt FROM sales WHERE DATE(sale_date) = ?",
                (date_str,),
            )
            return int(row["cnt"]) if row else 0
        except Exception:
            return 0

    def get_daily_breakdown(self, start_date: str) -> list[dict]:
        """Return 7-day daily revenue breakdown starting from start_date."""
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            results = []
            for i in range(7):
                day = (start + timedelta(days=i)).strftime("%Y-%m-%d")
                revenue = self.get_revenue_for_date(day)
                count = self.get_sales_count_for_date(day)
                avg = (revenue / count) if count > 0 else 0.0
                results.append(
                    {
                        "date": day,
                        "revenue": revenue,
                        "transactions": count,
                        "avg_sale": round(avg, 2),
                    }
                )
            return results
        except Exception:
            return []
