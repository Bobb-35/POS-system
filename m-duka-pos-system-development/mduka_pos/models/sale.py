"""
Sale model representing a complete sales transaction.
"""
from datetime import datetime

from models.sale_item import SaleItem


class Sale:
    """Represents a complete sale, including cart items and totals."""

    def __init__(self, cashier_id, cashier_name, payment_method, amount_tendered):
        """Initialize a Sale.

        Args:
            cashier_id: ID of the cashier processing the sale.
            cashier_name: Full name of the cashier.
            payment_method: Either 'Cash' or 'M-Pesa'.
            amount_tendered: Amount paid by customer.
        """
        self.sale_id = None
        self.cashier_id = cashier_id
        self.cashier_name = cashier_name
        self.payment_method = payment_method
        self.amount_tendered = float(amount_tendered) if amount_tendered else 0.0
        self.sale_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.items: list[SaleItem] = []

    def add_item(self, sale_item: SaleItem):
        """Add a SaleItem to the cart, merging with existing line if present."""
        for existing in self.items:
            if existing.product_id == sale_item.product_id:
                existing.quantity += sale_item.quantity
                return
        self.items.append(sale_item)

    def remove_item(self, product_id: int):
        """Remove a SaleItem from the cart by product_id."""
        self.items = [i for i in self.items if i.product_id != product_id]

    def clear_cart(self):
        """Remove all items from the cart."""
        self.items = []

    def calculate_total(self) -> float:
        """Return the total amount for this sale."""
        return round(sum(item.calculate_subtotal() for item in self.items), 2)

    def calculate_change(self) -> float:
        """Return the change due to the customer."""
        if self.payment_method == "M-Pesa":
            return 0.0
        change = self.amount_tendered - self.calculate_total()
        return round(max(change, 0.0), 2)

    def to_receipt_dict(self) -> dict:
        """Return a dictionary suitable for rendering a receipt."""
        return {
            "sale_id": self.sale_id,
            "cashier_name": self.cashier_name,
            "payment_method": self.payment_method,
            "amount_tendered": self.amount_tendered,
            "change_due": self.calculate_change(),
            "total_amount": self.calculate_total(),
            "sale_date": self.sale_date,
            "items": [item.to_dict() for item in self.items],
        }

    def __str__(self) -> str:
        return (
            f"Sale(id={self.sale_id}, cashier={self.cashier_name}, "
            f"total={self.calculate_total()})"
        )
