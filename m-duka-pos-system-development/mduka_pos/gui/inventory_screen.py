"""
Inventory Screen - admin-only product inventory management.

Also exports a DashboardHomePanel used by both Admin and Cashier dashboards.
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from managers.inventory_manager import InventoryManager
from managers.sales_manager import SalesManager
from models.product import Product
from gui.product_form import ProductForm
import config
from gui.theme import apply_theme, format_money


class InventoryScreen(tk.Frame):
    """Inventory management screen for admins."""

    def __init__(self, parent, user, dashboard=None):
        """Initialize the inventory screen."""
        super().__init__(parent, bg=config.THEME_BG)
        self.user = user
        self.dashboard = dashboard
        self.inventory = InventoryManager()
        self.sales_manager = SalesManager()
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh())

        self._build_ui()
        self._refresh()

    def _build_ui(self):
        """Build the inventory UI."""
        # Toolbar
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(6, 4), padx=8)
        ttk.Button(
            toolbar,
            text="Add Product",
            style="Primary.TButton",
            command=self._add_product,
        ).pack(side="left")
        ttk.Button(
            toolbar,
            text="Edit Product",
            style="Secondary.TButton",
            command=self._edit_product,
        ).pack(side="left", padx=(4, 0))
        ttk.Button(
            toolbar,
            text="Delete Product",
            style="Danger.TButton",
            command=self._delete_product,
        ).pack(side="left", padx=(4, 0))
        ttk.Button(
            toolbar,
            text="Refresh",
            style="Secondary.TButton",
            command=self._refresh,
        ).pack(side="left", padx=(4, 0))

        # Search
        search_frame = ttk.Frame(toolbar)
        search_frame.pack(side="right")
        ttk.Label(search_frame, text="Search:").pack(side="left")
        ttk.Entry(search_frame, textvariable=self.search_var, width=24).pack(
            side="left", padx=(4, 0)
        )

        # Treeview
        cols = (
            "id",
            "name",
            "category",
            "price",
            "stock",
            "threshold",
            "status",
            "barcode",
        )
        headers = (
            "ID",
            "Name",
            "Category",
            "Price",
            "Stock",
            "Threshold",
            "Status",
            "Barcode",
        )
        widths = (40, 160, 100, 80, 60, 80, 100, 120)
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=18)
        for c, h, w in zip(cols, headers, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="w")
        self.tree.column("id", anchor="center")
        self.tree.column("price", anchor="e")
        self.tree.column("stock", anchor="e")
        self.tree.column("threshold", anchor="e")
        self.tree.tag_configure("low", foreground=config.THEME_ORANGE)
        self.tree.tag_configure("out", foreground=config.THEME_RED)
        self.tree.tag_configure("ok", foreground="#222222")

        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="top", fill="both", expand=True, padx=8)

        self.tree.bind("<Double-1>", lambda e: self._edit_product())

        # Bottom alert panel
        self.alert_frame = tk.Frame(self, bg=config.THEME_BG, height=34)
        self.alert_frame.pack(fill="x", side="bottom", padx=8, pady=4)
        self.alert_frame.pack_propagate(False)
        self.alert_var = tk.StringVar(value="")
        self.alert_label = tk.Label(
            self.alert_frame,
            textvariable=self.alert_var,
            font=("Segoe UI", 10, "bold"),
            bg=config.THEME_BG,
            fg=config.THEME_ORANGE,
        )
        self.alert_label.pack(fill="both", expand=True)

    def _refresh(self):
        """Refresh the inventory list."""
        try:
            self.tree.delete(*self.tree.get_children())
            query = self.search_var.get().strip()
            products = self.inventory.search_products(query)
            for p in products:
                if p.is_out_of_stock():
                    tag = "out"
                elif p.is_low_stock():
                    tag = "low"
                else:
                    tag = "ok"
                status = p.stock_status()
                self.tree.insert(
                    "",
                    "end",
                    iid=str(p.product_id),
                    values=(
                        p.product_id,
                        p.name,
                        p.category,
                        f"{p.price:,.2f}",
                        p.stock_qty,
                        p.low_stock_threshold,
                        status,
                        p.barcode or "",
                    ),
                    tags=(tag,),
                )
            # Low stock alert
            low_count = self.inventory.get_low_stock_count()
            if low_count > 0:
                self.alert_var.set(
                    f" Low Stock Alert: {low_count} product(s) at or below threshold"
                )
                self.alert_label.configure(fg=config.THEME_ACCENT)
            else:
                self.alert_var.set(" All products are above low-stock threshold")
                self.alert_label.configure(fg=config.THEME_GREEN)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load inventory: {e}")

    def _selected_product(self) -> Product | None:
        """Return the currently selected product or None."""
        selection = self.tree.focus()
        if not selection:
            messagebox.showinfo(
                "Select Product",
                "Please select a product first.",
                parent=self,
            )
            return None
        try:
            product_id = int(selection)
        except ValueError:
            return None
        return self.inventory.get_product_by_id(product_id)

    def _add_product(self):
        """Open the add-product dialog."""
        ProductForm(
            self.winfo_toplevel(),
            product=None,
            on_save=lambda p: self._refresh(),
        )

    def _edit_product(self):
        """Open the edit-product dialog."""
        product = self._selected_product()
        if not product:
            return
        ProductForm(
            self.winfo_toplevel(),
            product=product,
            on_save=lambda p: self._refresh(),
        )

    def _delete_product(self):
        """Delete the selected product."""
        product = self._selected_product()
        if not product:
            return
        if not messagebox.askyesno(
            "Confirm Delete",
            f"Delete product '{product.name}'?",
            parent=self,
        ):
            return
        try:
            self.inventory.delete_product(product.product_id)
            messagebox.showinfo(
                "Deleted",
                f"Product '{product.name}' deleted successfully.",
                parent=self,
            )
            self._refresh()
        except ValueError as ve:
            messagebox.showerror("Cannot Delete", str(ve), parent=self)
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to delete product: {e}",
                parent=self,
            )


class DashboardHomePanel(tk.Frame):
    """Home dashboard with summary cards. Used by admin dashboard."""

    def __init__(self, parent, user, dashboard=None):
        """Initialize the home panel."""
        super().__init__(parent, bg=config.THEME_BG)
        self.user = user
        self.dashboard = dashboard
        self.inventory = InventoryManager()
        self.sales_manager = SalesManager()

        self._build_ui()
        self._refresh()

        # Auto-refresh every 30 seconds
        self._schedule_refresh()

    def _build_ui(self):
        """Build the dashboard home UI."""
        header = ttk.Frame(self)
        header.pack(fill="x", padx=14, pady=(14, 6))
        ttk.Label(
            header,
            text=f"Welcome, {self.user.full_name}!", style="Title.TLabel"
        ).pack(side="left")
        ttk.Label(
            header,
            text=f"Role: {self.user.role.title()}", foreground="#666666"
        ).pack(side="left", padx=(12, 0))

        # Cards row
        self.cards = ttk.Frame(self)
        self.cards.pack(fill="x", padx=14, pady=(6, 8))

        self.card_products = self._make_card(self.cards, "Total Products", "0")
        self.card_products.pack(side="left", fill="both", expand=True, padx=(0, 6))

        self.card_revenue = self._make_card(self.cards, "Today's Revenue", format_money(0))
        self.card_revenue.pack(side="left", fill="both", expand=True, padx=6)

        self.card_sales = self._make_card(self.cards, "Total Sales Today", "0")
        self.card_sales.pack(side="left", fill="both", expand=True, padx=6)

        self.card_low = self._make_card(self.cards, "Low Stock Alerts", "0", alert=True)
        self.card_low.pack(side="left", fill="both", expand=True, padx=(6, 0))

        # Activity panel
        activity = ttk.LabelFrame(self, text="Recent Activity", padding=6)
        activity.pack(fill="both", expand=True, padx=14, pady=(6, 14))

        cols = ("id", "date", "cashier", "method", "total")
        headers = ("ID", "Date/Time", "Cashier", "Method", "Total")
        widths = (60, 150, 160, 100, 120)
        self.activity_tree = ttk.Treeview(activity, columns=cols, show="headings", height=8)
        for c, h, w in zip(cols, headers, widths):
            self.activity_tree.heading(c, text=h)
            self.activity_tree.column(c, width=w, anchor="w")
        self.activity_tree.column("id", anchor="center")
        self.activity_tree.column("total", anchor="e")
        self.activity_tree.pack(fill="both", expand=True)

    def _make_card(self, parent, title: str, value: str, alert: bool = False) -> ttk.Frame:
        """Make a single summary card."""
        card = ttk.Frame(parent, style="Card.TFrame", padding=14)
        ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w")
        color = config.THEME_ACCENT if alert else config.THEME_PRIMARY
        card.value_label = tk.Label(
            card,
            text=value,
            font=("Segoe UI", 22, "bold"),
            fg=color,
            bg=config.THEME_WHITE,
        )
        card.value_label.pack(anchor="w", pady=(6, 0))
        return card

    def _refresh(self):
        """Refresh the home panel data."""
        try:
            product_count = self.inventory.get_product_count()
            low_count = self.inventory.get_low_stock_count()
            today_rev = self.sales_manager.get_today_revenue()
            today_count = self.sales_manager.get_today_sales_count()

            self.card_products.value_label.configure(text=str(product_count))
            self.card_revenue.value_label.configure(text=format_money(today_rev))
            self.card_sales.value_label.configure(text=str(today_count))

            # Low stock card - red badge if > 0
            self.card_low.value_label.configure(
                text=str(low_count),
                fg=config.THEME_ACCENT if low_count > 0 else config.THEME_GREEN,
            )

            # Recent activity
            self.activity_tree.delete(*self.activity_tree.get_children())
            history = self.sales_manager.get_sale_history()[:10]
            for s in history:
                self.activity_tree.insert(
                    "",
                    "end",
                    values=(
                        s["sale_id"],
                        s["sale_date"],
                        s["cashier_name"],
                        s["payment_method"],
                        f"{config.CURRENCY} {float(s['total_amount']):,.2f}",
                    ),
                )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh dashboard: {e}")

    def _schedule_refresh(self):
        """Refresh the dashboard periodically."""
        try:
            self._refresh()
        except Exception:
            pass
        self.after(30000, self._schedule_refresh)
