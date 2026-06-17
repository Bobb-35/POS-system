"""
Sales Screen - POS interface with product search, cart, and checkout.
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import os
import subprocess
import sys

from managers.sales_manager import SalesManager
from managers.inventory_manager import InventoryManager
from gui.receipt_dialog import ReceiptDialog
import config
from gui.theme import apply_theme, format_money


class SalesScreen(tk.Frame):
    """Two-column POS screen with product search on the left, cart on the right."""

    def __init__(self, parent, cashier_id, cashier_name, dashboard=None):
        """Initialize the sales screen.

        Args:
            parent: Parent container widget.
            cashier_id: ID of the logged-in cashier.
            cashier_name: Full name of the cashier.
            dashboard: Reference to the parent dashboard (optional).
        """
        super().__init__(parent, bg=config.THEME_BG)
        self.parent = parent
        self.cashier_id = cashier_id
        self.cashier_name = cashier_name
        self.dashboard = dashboard
        self.sales_manager = SalesManager()
        self.inventory = InventoryManager()
        self.latest_receipt_path = None

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_product_list())
        self.payment_var = tk.StringVar(value="Cash")
        self.tendered_var = tk.StringVar()
        self.change_var = tk.StringVar(value=format_money(0))
        self.total_var = tk.StringVar(value=format_money(0))

        self._build_ui()
        self._refresh_product_list()
        self._refresh_cart()

        # Subscribe to payment changes
        self.payment_var.trace_add("write", lambda *_: self._on_payment_change())
        self.tendered_var.trace_add("write", lambda *_: self._recalculate_change())

    # ---------- UI Builders ----------

    def _build_ui(self):
        """Build the two-column layout."""
        # Left: products panel
        left = ttk.LabelFrame(self, text="Products", padding=8)
        left.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)
        self._build_product_panel(left)

        # Right: cart panel
        right = ttk.LabelFrame(self, text="Cart", padding=8)
        right.pack(side="right", fill="both", expand=True, padx=(4, 8), pady=8)
        self._build_cart_panel(right)

    def _build_product_panel(self, parent):
        """Build the product search and listing panel."""
        # Search bar
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x", pady=(0, 6))
        ttk.Label(search_frame, text="Search:").pack(side="left")
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(6, 0))

        # Treeview
        cols = ("name", "category", "price", "stock")
        headers = ("Name", "Category", "Price (KES)", "Stock")
        widths = (180, 110, 90, 60)
        self.product_tree = ttk.Treeview(
            parent, columns=cols, show="headings", height=18
        )
        for c, h, w in zip(cols, headers, widths):
            self.product_tree.heading(c, text=h)
            self.product_tree.column(c, width=w, anchor="w")
        self.product_tree.column("price", anchor="e")
        self.product_tree.column("stock", anchor="e")
        self.product_tree.tag_configure(
            "low",
            foreground="#8b1a1a",
            background="#fff1f1",
        )
        self.product_tree.tag_configure("ok", foreground="#222222")

        scrollbar = ttk.Scrollbar(
            parent, orient="vertical", command=self.product_tree.yview
        )
        self.product_tree.configure(yscrollcommand=scrollbar.set)
        self.product_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Bind double-click to add to cart
        self.product_tree.bind("<Double-1>", lambda e: self._add_selected_to_cart())

        # Add to cart button
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill="x", pady=(6, 0))
        ttk.Button(
            btn_frame,
            text="Add to Cart",
            style="Primary.TButton",
            command=self._add_selected_to_cart,
        ).pack(side="left")

    def _build_cart_panel(self, parent):
        """Build the cart panel."""
        footer = ttk.Frame(parent)
        footer.pack(side="bottom", fill="x", pady=(8, 0))

        # Payment section
        pay_frame = ttk.LabelFrame(footer, text="Payment", padding=6)
        pay_frame.pack(fill="x")

        ttk.Label(pay_frame, text="Method:").grid(row=0, column=0, sticky="w", pady=1)
        ttk.Combobox(
            pay_frame,
            textvariable=self.payment_var,
            values=["Cash", "M-Pesa"],
            state="readonly",
            width=12,
        ).grid(row=0, column=1, sticky="w", padx=(6, 0), pady=1)

        ttk.Label(pay_frame, text="Amount Tendered:").grid(row=1, column=0, sticky="w", pady=1)
        self.tendered_entry = ttk.Entry(pay_frame, textvariable=self.tendered_var, width=14)
        self.tendered_entry.grid(row=1, column=1, sticky="w", padx=(6, 0), pady=1)

        ttk.Label(pay_frame, text="Balance / Change:").grid(row=2, column=0, sticky="w", pady=1)
        ttk.Label(
            pay_frame,
            textvariable=self.change_var,
            font=("Segoe UI", 10, "bold"),
            foreground=config.THEME_GREEN,
            background=config.THEME_BG,
        ).grid(row=2, column=1, sticky="w", padx=(6, 0), pady=1)

        # Finish sale action
        sale_actions = ttk.Frame(footer)
        sale_actions.pack(fill="x", pady=(6, 0))
        ttk.Button(
            sale_actions,
            text="Finish Sale",
            style="Primary.TButton",
            command=self._process_sale,
        ).pack(side="left", fill="x", expand=True)
        ttk.Button(
            sale_actions,
            text="Print Receipt",
            style="Secondary.TButton",
            command=self._print_last_receipt,
        ).pack(side="left", padx=(6, 0))
        ttk.Button(
            sale_actions,
            text="Receipts Folder",
            style="Secondary.TButton",
            command=self._open_receipts_folder,
        ).pack(side="left", padx=(6, 0))

        # Cart treeview
        cols = ("name", "qty", "price", "subtotal")
        headers = ("Product", "Qty", "Unit Price", "Subtotal")
        widths = (160, 50, 80, 90)
        self.cart_tree = ttk.Treeview(
            parent, columns=cols, show="headings", height=8
        )
        for c, h, w in zip(cols, headers, widths):
            self.cart_tree.heading(c, text=h)
            self.cart_tree.column(c, width=w, anchor="w")
        self.cart_tree.column("qty", anchor="e")
        self.cart_tree.column("price", anchor="e")
        self.cart_tree.column("subtotal", anchor="e")

        scrollbar = ttk.Scrollbar(
            parent, orient="vertical", command=self.cart_tree.yview
        )
        self.cart_tree.configure(yscrollcommand=scrollbar.set)
        self.cart_tree.pack(side="top", fill="both", expand=True)
        self.cart_tree.pack_propagate(True)

        # Total label
        total_frame = ttk.Frame(parent)
        total_frame.pack(fill="x", pady=(8, 0))
        ttk.Label(total_frame, text="TOTAL:", style="Subtitle.TLabel").pack(side="left")
        ttk.Label(
            total_frame,
            textvariable=self.total_var,
            font=("Segoe UI", 14, "bold"),
            foreground=config.THEME_PRIMARY,
            background=config.THEME_BG,
        ).pack(side="right")

        # Action buttons
        action_frame = ttk.Frame(parent)
        action_frame.pack(fill="x", pady=(8, 0))
        ttk.Button(
            action_frame,
            text="Remove Item",
            style="Danger.TButton",
            command=self._remove_selected,
        ).pack(side="left")
        ttk.Button(
            action_frame,
            text="Clear Cart",
            style="Secondary.TButton",
            command=self._clear_cart,
        ).pack(side="left", padx=(6, 0))

    # ---------- Logic ----------

    def _refresh_product_list(self):
        """Refresh the product list with search filter applied."""
        try:
            self.product_tree.delete(*self.product_tree.get_children())
            query = self.search_var.get().strip()
            products = self.inventory.search_products(query)
            for p in products:
                tag = "low" if p.is_low_stock() else "ok"
                self.product_tree.insert(
                    "",
                    "end",
                    iid=str(p.product_id),
                    values=(
                        p.name,
                        p.category,
                        f"{p.price:,.2f}",
                        p.stock_qty,
                    ),
                    tags=(tag,),
                )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load products: {e}")

    def _add_selected_to_cart(self):
        """Prompt for quantity and add the selected product to the cart."""
        selection = self.product_tree.focus()
        if not selection:
            messagebox.showinfo(
                "Select Product",
                "Please select a product from the list first.",
                parent=self,
            )
            return
        try:
            product_id = int(selection)
        except ValueError:
            return
        product = self.inventory.get_product_by_id(product_id)
        if not product:
            messagebox.showerror("Error", "Product not found.", parent=self)
            return
        if product.is_out_of_stock():
            messagebox.showerror(
                "Out of Stock",
                f"{product.name} is out of stock.",
                parent=self,
            )
            return
        # Ask for quantity
        qty_str = simpledialog.askinteger(
            "Quantity",
            f"How many of '{product.name}'?\n(Available: {product.stock_qty})",
            parent=self,
            minvalue=1,
            maxvalue=product.stock_qty,
        )
        if qty_str is None:
            return
        ok = self.sales_manager.add_to_cart(product, qty_str)
        if not ok:
            messagebox.showerror(
                "Stock Error",
                "Cannot add product: insufficient stock.",
                parent=self,
            )
            return
        self._refresh_cart()
        self._refresh_product_list()

    def _remove_selected(self):
        """Remove the selected line from the cart."""
        selection = self.cart_tree.focus()
        if not selection:
            messagebox.showinfo(
                "Select Item",
                "Please select an item from the cart to remove.",
                parent=self,
            )
            return
        try:
            product_id = int(selection)
        except ValueError:
            return
        self.sales_manager.remove_from_cart(product_id)
        self._refresh_cart()

    def _clear_cart(self):
        """Clear the cart after confirmation."""
        if not self.sales_manager.get_cart_items():
            return
        if not messagebox.askyesno(
            "Confirm",
            "Clear the entire cart?",
            parent=self,
        ):
            return
        self.sales_manager.clear_cart()
        self._refresh_cart()
        self._refresh_product_list()

    def _refresh_cart(self):
        """Refresh the cart treeview and total display."""
        try:
            self.cart_tree.delete(*self.cart_tree.get_children())
            items = self.sales_manager.get_cart_items()
            for item in items:
                self.cart_tree.insert(
                    "",
                    "end",
                    iid=str(item.product_id),
                    values=(
                        item.product_name,
                        item.quantity,
                        f"{item.unit_price:,.2f}",
                        f"{item.calculate_subtotal():,.2f}",
                    ),
                )
            self.total_var.set(format_money(self.sales_manager.get_cart_total()))
            self._recalculate_change()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh cart: {e}")

    def _on_payment_change(self):
        """Adjust UI when payment method changes."""
        method = self.payment_var.get()
        if method == "M-Pesa":
            self.tendered_entry.configure(state="disabled")
            self.tendered_var.set("")
            self.change_var.set(format_money(0))
        else:
            self.tendered_entry.configure(state="normal")

    def _recalculate_change(self):
        """Recalculate change based on tendered amount."""
        if self.payment_var.get() != "Cash":
            return
        try:
            tendered = float(self.tendered_var.get() or 0)
        except ValueError:
            tendered = 0.0
        total = self.sales_manager.get_cart_total()
        change = max(tendered - total, 0.0)
        self.change_var.set(format_money(change))

    def _process_sale(self):
        """Validate the sale and persist it."""
        items = self.sales_manager.get_cart_items()
        if not items:
            messagebox.showerror(
                "Empty Cart",
                "Add at least one item to the cart before processing a sale.",
                parent=self,
            )
            return
        method = self.payment_var.get()
        tendered = 0.0
        if method == "Cash":
            try:
                tendered = float(self.tendered_var.get() or 0)
            except ValueError:
                messagebox.showerror(
                    "Invalid Amount",
                    "Please enter a valid amount tendered.",
                    parent=self,
                )
                return
            total = self.sales_manager.get_cart_total()
            if tendered < total:
                messagebox.showerror(
                    "Insufficient Tender",
                    f"Amount tendered must be at least {format_money(total)}.",
                    parent=self,
                )
                return
        try:
            sale = self.sales_manager.process_sale(
                cashier_id=self.cashier_id,
                cashier_name=self.cashier_name,
                payment_method=method,
                amount_tendered=tendered,
            )
        except ValueError as ve:
            messagebox.showerror("Sale Failed", str(ve), parent=self)
            return
        except Exception as e:
            messagebox.showerror(
                "Sale Failed",
                f"An unexpected error occurred: {e}",
                parent=self,
            )
            return

        # Show receipt
        try:
            dialog = ReceiptDialog(self.winfo_toplevel(), sale)
            self.latest_receipt_path = getattr(dialog, "receipt_path", None)
            if self.dashboard is not None:
                self.dashboard.latest_sale = sale
                self.dashboard.latest_receipt_path = self.latest_receipt_path
            self._show_post_sale_actions()
        except Exception as e:
            messagebox.showerror(
                "Receipt Error",
                f"Sale succeeded but failed to show receipt: {e}",
                parent=self,
            )

        self._refresh_product_list()
        self._refresh_cart()
        self.tendered_var.set("")

    def _open_last_receipt(self):
        """Open the most recently generated receipt file."""
        if not self.latest_receipt_path or not os.path.exists(self.latest_receipt_path):
            messagebox.showinfo(
                "No Receipt",
                "No saved receipt is available yet. Complete a sale first.",
                parent=self,
            )
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(self.latest_receipt_path)
            else:
                subprocess.Popen(["xdg-open", self.latest_receipt_path])
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open receipt: {e}", parent=self)

    def _print_last_receipt(self):
        """Print the most recently generated receipt file."""
        if not self.latest_receipt_path or not os.path.exists(self.latest_receipt_path):
            messagebox.showinfo(
                "No Receipt",
                "No saved receipt is available yet. Complete a sale first.",
                parent=self,
            )
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(self.latest_receipt_path, "print")
                return
            subprocess.Popen(["lp", self.latest_receipt_path])
        except Exception:
            try:
                self._open_last_receipt()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to print receipt: {e}", parent=self)

    def _open_receipts_folder(self):
        """Open the folder where receipt files are saved."""
        folder = config.RECEIPTS_DIR
        try:
            if sys.platform.startswith("win"):
                os.startfile(folder)
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open receipts folder: {e}", parent=self)

    def _show_post_sale_actions(self):
        """Display a clear post-sale prompt with receipt actions."""
        try:
            if hasattr(self, "post_sale_frame") and self.post_sale_frame.winfo_exists():
                self.post_sale_frame.destroy()
            self.post_sale_frame = ttk.LabelFrame(self, text="Sale Complete", padding=10)
            self.post_sale_frame.pack(side="bottom", fill="x", padx=8, pady=(0, 8))
            ttk.Label(
                self.post_sale_frame,
                text="Receipt created. Print it now or open the saved file.",
                foreground=config.THEME_PRIMARY,
            ).pack(anchor="w", pady=(0, 8))
            button_row = ttk.Frame(self.post_sale_frame)
            button_row.pack(fill="x")
            ttk.Button(
                button_row,
                text="Print Receipt",
                style="Primary.TButton",
                command=self._print_last_receipt,
            ).pack(side="left")
            ttk.Button(
                button_row,
                text="Open Receipt",
                style="Secondary.TButton",
                command=self._open_last_receipt,
            ).pack(side="left", padx=(6, 0))
            ttk.Button(
                button_row,
                text="Receipts Folder",
                style="Secondary.TButton",
                command=self._open_receipts_folder,
            ).pack(side="left", padx=(6, 0))
        except Exception:
            pass
