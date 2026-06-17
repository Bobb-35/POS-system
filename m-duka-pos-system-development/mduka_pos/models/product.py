"""
Product model representing an inventory item.
"""


class Product:
    """Represents a product in the inventory."""

    def __init__(
        self,
        product_id,
        name,
        category,
        price,
        stock_qty,
        low_stock_threshold=5,
        barcode=None,
        created_at=None,
    ):
        """Initialize a Product instance.

        Args:
            product_id: Unique identifier for the product.
            name: Product name.
            category: Product category.
            price: Unit price in KES.
            stock_qty: Available quantity.
            low_stock_threshold: Reorder threshold (default 5).
            barcode: Optional barcode identifier.
            created_at: ISO 8601 timestamp of product creation.
        """
        self.product_id = product_id
        self.name = name
        self.category = category
        self.price = float(price) if price is not None else 0.0
        self.stock_qty = int(stock_qty) if stock_qty is not None else 0
        self.low_stock_threshold = int(low_stock_threshold or 5)
        self.barcode = barcode
        self.created_at = created_at

    def is_low_stock(self) -> bool:
        """Return True if stock is at or below threshold."""
        return self.stock_qty <= self.low_stock_threshold

    def is_out_of_stock(self) -> bool:
        """Return True if product is out of stock."""
        return self.stock_qty <= 0

    def stock_status(self) -> str:
        """Return human-readable stock status."""
        if self.is_out_of_stock():
            return "Out of Stock"
        if self.is_low_stock():
            return "Low Stock"
        return "OK"

    def to_dict(self) -> dict:
        """Return a dictionary representation of the product."""
        return {
            "product_id": self.product_id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "stock_qty": self.stock_qty,
            "low_stock_threshold": self.low_stock_threshold,
            "barcode": self.barcode,
            "created_at": self.created_at,
        }

    def __str__(self) -> str:
        return f"Product(id={self.product_id}, name={self.name}, stock={self.stock_qty})"
