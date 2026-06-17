"""
SaleItem model representing a single line item on a sale.
"""


class SaleItem:
    """Represents a single product line within a sale."""

    def __init__(self, product_id, product_name, unit_price, quantity):
        """Initialize a SaleItem.

        Args:
            product_id: The product identifier.
            product_name: Name of the product at time of sale.
            unit_price: Price per unit in KES.
            quantity: Number of units purchased.
        """
        self.product_id = product_id
        self.product_name = product_name
        self.unit_price = float(unit_price) if unit_price is not None else 0.0
        self.quantity = int(quantity) if quantity is not None else 0

    def calculate_subtotal(self) -> float:
        """Return the subtotal for this line item."""
        return round(self.unit_price * self.quantity, 2)

    def to_dict(self) -> dict:
        """Return a dictionary representation."""
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "unit_price": self.unit_price,
            "quantity": self.quantity,
            "subtotal": self.calculate_subtotal(),
        }

    def __str__(self) -> str:
        return (
            f"SaleItem(product={self.product_name}, qty={self.quantity}, "
            f"subtotal={self.calculate_subtotal()})"
        )
