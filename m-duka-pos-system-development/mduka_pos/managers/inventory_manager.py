"""
Inventory Manager - handles product CRUD and stock operations.
"""
from datetime import datetime

from database.db_manager import DatabaseManager
from models.product import Product
import config


class InventoryManager:
    """Manages product inventory CRUD and stock levels."""

    def __init__(self):
        """Initialize the InventoryManager."""
        self.db = DatabaseManager()

    def add_product(self, product: Product) -> bool:
        """Add a new product to the inventory.

        Args:
            product: A Product instance to insert.

        Returns:
            True on success, False otherwise.
        """
        try:
            if not product.name or not product.name.strip():
                return False
            if product.price <= 0:
                return False
            if product.stock_qty < 0:
                return False
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.db.insert(
                "products",
                {
                    "name": product.name.strip(),
                    "category": product.category,
                    "price": product.price,
                    "stock_qty": product.stock_qty,
                    "low_stock_threshold": product.low_stock_threshold,
                    "barcode": product.barcode,
                    "created_at": now,
                },
            )
            return True
        except Exception:
            return False

    def update_product(self, product: Product) -> bool:
        """Update an existing product by product_id."""
        try:
            if not product.product_id:
                return False
            if not product.name or not product.name.strip():
                return False
            if product.price <= 0 or product.stock_qty < 0:
                return False
            self.db.update(
                "products",
                {
                    "name": product.name.strip(),
                    "category": product.category,
                    "price": product.price,
                    "stock_qty": product.stock_qty,
                    "low_stock_threshold": product.low_stock_threshold,
                    "barcode": product.barcode,
                },
                "product_id = ?",
                (product.product_id,),
            )
            return True
        except Exception:
            return False

    def delete_product(self, product_id: int) -> bool:
        """Delete a product if it has no historical sales records.

        Returns True if deleted, raises ValueError if blocked by sales history.
        """
        try:
            # Block deletion if product has been sold
            existing = self.db.fetch_one(
                "SELECT COUNT(*) AS cnt FROM sale_items WHERE product_id = ?",
                (product_id,),
            )
            if existing and existing["cnt"] > 0:
                raise ValueError(
                    "Cannot delete: product has existing sales records."
                )
            self.db.delete("products", "product_id = ?", (product_id,))
            return True
        except ValueError:
            raise
        except Exception as e:
            raise RuntimeError(f"Failed to delete product: {e}")

    def get_product_by_id(self, product_id: int) -> Product | None:
        """Return a Product by its id, or None."""
        try:
            row = self.db.fetch_one(
                "SELECT * FROM products WHERE product_id = ?", (product_id,)
            )
            if not row:
                return None
            return Product(
                product_id=row["product_id"],
                name=row["name"],
                category=row["category"],
                price=row["price"],
                stock_qty=row["stock_qty"],
                low_stock_threshold=row["low_stock_threshold"],
                barcode=row["barcode"],
                created_at=row["created_at"],
            )
        except Exception:
            return None

    def get_all_products(self) -> list[Product]:
        """Return all products ordered by name."""
        try:
            rows = self.db.fetch_all(
                "SELECT * FROM products ORDER BY name ASC"
            )
            return [self._row_to_product(row) for row in rows]
        except Exception:
            return []

    def search_products(self, query: str) -> list[Product]:
        """Search products by name or category (partial, case-insensitive)."""
        try:
            if not query:
                return self.get_all_products()
            q = f"%{query.strip()}%"
            rows = self.db.fetch_all(
                """
                SELECT * FROM products
                WHERE LOWER(name) LIKE LOWER(?) OR LOWER(category) LIKE LOWER(?)
                ORDER BY name ASC
                """,
                (q, q),
            )
            return [self._row_to_product(row) for row in rows]
        except Exception:
            return []

    def get_low_stock_items(self) -> list[Product]:
        """Return products at or below their low_stock_threshold."""
        try:
            rows = self.db.fetch_all(
                """
                SELECT * FROM products
                WHERE stock_qty <= low_stock_threshold
                ORDER BY stock_qty ASC
                """
            )
            return [self._row_to_product(row) for row in rows]
        except Exception:
            return []

    def deduct_stock(self, product_id: int, quantity: int) -> bool:
        """Reduce stock by quantity. Returns True on success."""
        try:
            product = self.get_product_by_id(product_id)
            if not product:
                return False
            new_qty = product.stock_qty - quantity
            if new_qty < 0:
                return False
            self.db.update(
                "products",
                {"stock_qty": new_qty},
                "product_id = ?",
                (product_id,),
            )
            return True
        except Exception:
            return False

    def _row_to_product(self, row: dict) -> Product:
        """Convert a database row to a Product instance."""
        return Product(
            product_id=row["product_id"],
            name=row["name"],
            category=row["category"],
            price=row["price"],
            stock_qty=row["stock_qty"],
            low_stock_threshold=row["low_stock_threshold"],
            barcode=row["barcode"],
            created_at=row["created_at"],
        )

    def get_product_count(self) -> int:
        """Return total number of products."""
        try:
            row = self.db.fetch_one("SELECT COUNT(*) AS cnt FROM products")
            return row["cnt"] if row else 0
        except Exception:
            return 0

    def get_low_stock_count(self) -> int:
        """Return count of low-stock products."""
        try:
            row = self.db.fetch_one(
                """
                SELECT COUNT(*) AS cnt FROM products
                WHERE stock_qty <= low_stock_threshold
                """
            )
            return row["cnt"] if row else 0
        except Exception:
            return 0
