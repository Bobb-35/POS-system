"""
Cashier Dashboard - simplified main window for cashiers.
"""
import tkinter as tk
from tkinter import ttk, messagebox

import config
from gui.theme import apply_theme


class CashierDashboard(tk.Toplevel):
    """Main cashier window with Sales and Logout navigation."""

    def __init__(self, parent, user, on_logout=None):
        """Initialize the CashierDashboard."""
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.on_logout = on_logout
        self.latest_sale = None
        self.latest_receipt_path = None

        self.title(f"{config.APP_TITLE} - Cashier")
        self.geometry(config.CASHIER_WINDOW_SIZE)
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        self.minsize(1100, 700)
        apply_theme(self)
        self.configure(background=config.THEME_BG)

        self._build_layout()
        self._show_sales()
        self.protocol("WM_DELETE_WINDOW", self._logout)

    def _build_layout(self):
        """Build the main dashboard layout."""
        # Top bar
        self.top_bar = tk.Frame(self, bg=config.THEME_PRIMARY, height=52)
        self.top_bar.pack(side="top", fill="x")
        self.top_bar.pack_propagate(False)

        tk.Label(
            self.top_bar,
            text=config.APP_TITLE,
            font=("Segoe UI", 14, "bold"),
            fg="#ffffff",
            bg=config.THEME_PRIMARY,
        ).pack(side="left", padx=14)

        self.user_var = tk.StringVar()
        self.user_var.set(f"Cashier: {self.user.full_name}")
        tk.Label(
            self.top_bar,
            textvariable=self.user_var,
            fg="#ffffff",
            bg=config.THEME_PRIMARY,
            font=("Segoe UI", 10),
        ).pack(side="right", padx=(0, 6))

        self.clock_var = tk.StringVar()
        tk.Label(
            self.top_bar,
            textvariable=self.clock_var,
            fg="#ffffff",
            bg=config.THEME_PRIMARY,
            font=("Segoe UI", 10),
        ).pack(side="right", padx=(0, 14))

        self._tick_clock()

        # Main area
        main = tk.Frame(self, bg=config.THEME_BG)
        main.pack(side="top", fill="both", expand=True)

        # Sidebar
        self.sidebar = tk.Frame(main, bg="#13302a", width=190)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ttk.Label(
            self.sidebar,
            text="MENU",
            foreground="#aac9b5",
            background="#13302a",
            font=("Segoe UI", 9, "bold"),
            padding=(12, 14, 0, 4),
        ).pack(anchor="w", padx=(12, 0), pady=(6, 0))

        nav_items = [
            ("Sales", self._show_sales),
            ("Logout", self._logout),
        ]
        for label, cmd in nav_items:
            tk.Button(
                self.sidebar,
                text=label,
                command=cmd,
                bg="#13302a",
                fg="#ffffff",
                activebackground=config.THEME_PRIMARY,
                activeforeground="#ffffff",
                font=("Segoe UI", 11, "bold"),
                anchor="w",
                padx=18,
                pady=10,
                relief="flat",
                bd=0,
                cursor="hand2",
            ).pack(fill="x")

        # Content frame
        self.content = tk.Frame(main, bg=config.THEME_BG)
        self.content.pack(side="left", fill="both", expand=True)

    def _tick_clock(self):
        """Update the live clock display."""
        try:
            from datetime import datetime
            self.clock_var.set(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            self.after(1000, self._tick_clock)
        except Exception:
            pass

    def _clear_content(self):
        """Clear the content frame."""
        for child in self.content.winfo_children():
            try:
                child.destroy()
            except Exception:
                pass

    def _show_sales(self):
        """Show the POS sales screen."""
        self._clear_content()
        try:
            from gui.sales_screen import SalesScreen
            screen = SalesScreen(
                self.content,
                cashier_id=self.user.user_id,
                cashier_name=self.user.full_name,
                dashboard=self,
            )
            screen.pack(fill="both", expand=True)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load sales screen: {e}")

    def _open_latest_receipt(self):
        """Open the most recent receipt in the receipt dialog."""
        if self.latest_sale is None:
            messagebox.showinfo(
                "No Receipt",
                "Complete a sale first to open the receipt.",
                parent=self,
            )
            return
        try:
            from gui.receipt_dialog import ReceiptDialog
            ReceiptDialog(self, self.latest_sale)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open receipt: {e}", parent=self)

    def _print_latest_receipt(self):
        """Print the latest saved receipt file directly."""
        if not self.latest_receipt_path or not os.path.exists(self.latest_receipt_path):
            messagebox.showinfo(
                "No Receipt",
                "Complete a sale first to print the receipt.",
                parent=self,
            )
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(self.latest_receipt_path, "print")
                return
            subprocess.Popen(["lp", self.latest_receipt_path])
        except Exception as e:
            messagebox.showerror("Error", f"Failed to print receipt: {e}", parent=self)

    def _logout(self):
        """Log out and return to the login window."""
        try:
            from managers.auth_manager import AuthManager
            AuthManager().logout()
        except Exception:
            pass
        if self.on_logout:
            self.destroy()
            self.on_logout()
        else:
            self.destroy()
