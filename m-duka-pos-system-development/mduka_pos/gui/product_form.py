"""
Product Form - Add/Edit product dialog.
"""
import tkinter as tk
from tkinter import ttk, messagebox

from models.product import Product
from managers.inventory_manager import InventoryManager
import config
from gui.theme import apply_theme, format_money


class ProductForm(tk.Toplevel):
    """Add or edit a product. Inline validation, numeric-only fields."""

    def __init__(self, parent, product: Product = None, on_save=None):
        """Initialize the ProductForm.

        Args:
            parent: Parent widget.
            product: Existing product for editing; None creates a new product.
            on_save: Callback invoked when save succeeds (receives the saved Product).
        """
        super().__init__(parent)
        self.parent = parent
        self.product = product
        self.on_save = on_save
        self.inventory = InventoryManager()
        self.editing = product is not None

        self.title("Edit Product" if self.editing else "Add Product")
        self.geometry(config.PRODUCT_FORM_SIZE)
        self.resizable(False, False)
        self.configure(background=config.THEME_BG)
        apply_theme(self)

        # Center window relative to parent
        try:
            self.transient(parent)
            self.grab_set()
            self.update_idletasks()
            px = parent.winfo_rootx()
            py = parent.winfo_rooty()
            pw = parent.winfo_width()
            ph = parent.winfo_height()
            w = 450
            h = 500
            x = px + (pw // 2) - (w // 2)
            y = py + (ph // 2) - (h // 2)
            self.geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            pass

        self._build_form()

    def _build_form(self):
        """Build the product entry form."""
        container = ttk.Frame(self, padding=18)
        container.pack(fill="both", expand=True)

        ttk.Label(
            container,
            text="Product Details" if not self.editing else "Edit Product",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 12))

        # Name
        ttk.Label(container, text="Name:").pack(anchor="w")
        self.name_var = tk.StringVar(value=self.product.name if self.editing else "")
        ttk.Entry(container, textvariable=self.name_var, width=50).pack(fill="x", pady=(2, 2))
        self.name_error = self._error_label(container)

        # Category
        ttk.Label(container, text="Category:").pack(anchor="w", pady=(8, 0))
        self.category_var = tk.StringVar(
            value=self.product.category if self.editing else config.PRODUCT_CATEGORIES[0]
        )
        ttk.Combobox(
            container,
            textvariable=self.category_var,
            values=config.PRODUCT_CATEGORIES,
            state="readonly",
            width=48,
        ).pack(fill="x", pady=(2, 2))
        self.category_error = self._error_label(container)

        # Price
        ttk.Label(container, text="Price (KES):").pack(anchor="w", pady=(8, 0))
        self.price_var = tk.StringVar(
            value=str(self.product.price) if self.editing else ""
        )
        validate_price = (self.register(self._validate_float), "%P")
        ttk.Entry(
            container,
            textvariable=self.price_var,
            width=20,
            validate="key",
            validatecommand=validate_price,
        ).pack(anchor="w", pady=(2, 2))
        self.price_error = self._error_label(container)

        # Stock Qty
        ttk.Label(container, text="Stock Quantity:").pack(anchor="w", pady=(8, 0))
        self.stock_var = tk.StringVar(
            value=str(self.product.stock_qty) if self.editing else "0"
        )
        validate_int = (self.register(self._validate_int), "%P")
        ttk.Entry(
            container,
            textvariable=self.stock_var,
            width=20,
            validate="key",
            validatecommand=validate_int,
        ).pack(anchor="w", pady=(2, 2))
        self.stock_error = self._error_label(container)

        # Low Stock Threshold
        ttk.Label(container, text="Low Stock Threshold:").pack(anchor="w", pady=(8, 0))
        self.threshold_var = tk.StringVar(
            value=str(self.product.low_stock_threshold) if self.editing else "5"
        )
        ttk.Entry(
            container,
            textvariable=self.threshold_var,
            width=20,
            validate="key",
            validatecommand=validate_int,
        ).pack(anchor="w", pady=(2, 2))
        self.threshold_error = self._error_label(container)

        # Barcode
        ttk.Label(container, text="Barcode (optional):").pack(anchor="w", pady=(8, 0))
        self.barcode_var = tk.StringVar(
            value=self.product.barcode if self.editing and self.product.barcode else ""
        )
        ttk.Entry(container, textvariable=self.barcode_var, width=50).pack(
            fill="x", pady=(2, 2)
        )
        self.barcode_error = self._error_label(container)

        # Buttons
        btn_row = ttk.Frame(container)
        btn_row.pack(fill="x", pady=(14, 0))
        ttk.Button(
            btn_row,
            text="Cancel",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side="right")
        ttk.Button(
            btn_row,
            text="Save",
            style="Primary.TButton",
            command=self._save,
        ).pack(side="right", padx=(0, 8))

    def _error_label(self, parent) -> tk.Label:
        """Create a small red error label for a field."""
        label = tk.Label(
            parent,
            text="",
            fg=config.THEME_ACCENT,
            bg=config.THEME_BG,
            font=("Segoe UI", 8),
            anchor="w",
        )
        label.pack(fill="x")
        return label

    def _validate_float(self, value: str) -> bool:
        """Allow only valid float input (or empty)."""
        if value == "":
            return True
        try:
            float(value)
            return True
        except ValueError:
            return False

    def _validate_int(self, value: str) -> bool:
        """Allow only valid integer input (or empty)."""
        if value == "":
            return True
        try:
            int(value)
            return str(int(value)) == value.lstrip("+") or value == "0"
        except ValueError:
            return False

    def _set_errors(self, errors: dict):
        """Populate error labels from a dict keyed by field name."""
        fields = {
            "name": self.name_error,
            "category": self.category_error,
            "price": self.price_error,
            "stock": self.stock_error,
            "threshold": self.threshold_error,
            "barcode": self.barcode_error,
        }
        for f, label in fields.items():
            label.configure(text=errors.get(f, ""))

    def _save(self):
        """Validate fields and persist the product."""
        errors = {}
        name = self.name_var.get().strip()
        category = self.category_var.get().strip()
        price_str = self.price_var.get().strip()
        stock_str = self.stock_var.get().strip()
        threshold_str = self.threshold_var.get().strip() or "5"
        barcode = self.barcode_var.get().strip() or None

        if not name:
            errors["name"] = "Name is required."
        if not category:
            errors["category"] = "Category is required."
        try:
            price = float(price_str) if price_str else 0.0
            if price <= 0:
                errors["price"] = "Price must be greater than 0."
        except ValueError:
            errors["price"] = "Enter a valid number."
            price = 0.0
        try:
            stock = int(stock_str) if stock_str else 0
            if stock < 0:
                errors["stock"] = "Stock cannot be negative."
        except ValueError:
            errors["stock"] = "Enter a valid integer."
            stock = 0
        try:
            threshold = int(threshold_str) if threshold_str else 5
            if threshold < 0:
                errors["threshold"] = "Threshold cannot be negative."
        except ValueError:
            errors["threshold"] = "Enter a valid integer."
            threshold = 5

        self._set_errors(errors)
        if errors:
            return

        try:
            if self.editing:
                product = Product(
                    product_id=self.product.product_id,
                    name=name,
                    category=category,
                    price=price,
                    stock_qty=stock,
                    low_stock_threshold=threshold,
                    barcode=barcode,
                    created_at=self.product.created_at,
                )
                ok = self.inventory.update_product(product)
                action = "update"
            else:
                product = Product(
                    product_id=None,
                    name=name,
                    category=category,
                    price=price,
                    stock_qty=stock,
                    low_stock_threshold=threshold,
                    barcode=barcode,
                )
                ok = self.inventory.add_product(product)
                action = "save"
            if ok:
                messagebox.showinfo(
                    "Success",
                    f"Product {action}d successfully.",
                    parent=self,
                )
                if self.on_save:
                    try:
                        self.on_save(product)
                    except Exception:
                        pass
                self.destroy()
            else:
                messagebox.showerror(
                    "Error",
                    "Failed to save product. Please try again.",
                    parent=self,
                )
        except Exception as e:
            messagebox.showerror(
                "Error", f"An unexpected error occurred: {e}", parent=self
            )
