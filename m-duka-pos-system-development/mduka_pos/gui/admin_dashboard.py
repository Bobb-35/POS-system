"""
Admin Dashboard - the main admin window with sidebar navigation.
"""
import tkinter as tk
from tkinter import ttk, messagebox

from managers.inventory_manager import InventoryManager
from managers.sales_manager import SalesManager
import config
from gui.theme import apply_theme, format_money


class AdminDashboard(tk.Toplevel):
    """Main admin window with navigation sidebar and content panels."""

    def __init__(self, parent, user, on_logout=None):
        """Initialize the AdminDashboard."""
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.on_logout = on_logout
        self.inventory = InventoryManager()
        self.sales_manager = SalesManager()

        self.title(f"{config.APP_TITLE} - Admin")
        self.geometry(config.ADMIN_WINDOW_SIZE)
        self.state("zoomed") if hasattr(self, "state") else None
        self.minsize(1100, 700)
        apply_theme(self)
        self.configure(background=config.THEME_BG)

        self._build_layout()
        self._show_dashboard()
        self.protocol("WM_DELETE_WINDOW", self._logout)

    # ---------- Layout ----------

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

        # User info and clock
        self.user_var = tk.StringVar()
        self.user_var.set(f"Admin: {self.user.full_name}")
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

        self.nav_buttons = {}
        nav_items = [
            ("Dashboard", self._show_dashboard),
            ("Products", self._show_inventory),
            ("Sales", self._show_sales),
            ("Users", self._show_users),
            ("Reports", self._show_reports),
            ("Logout", self._logout),
        ]
        for label, cmd in nav_items:
            btn = tk.Button(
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
            )
            btn.pack(fill="x")
            self.nav_buttons[label] = btn

        # Content frame
        self.content = tk.Frame(main, bg=config.THEME_BG)
        self.content.pack(side="left", fill="both", expand=True)

        # Track currently displayed screens
        self._current_screen = None

    def _tick_clock(self):
        """Update the live clock display."""
        try:
            from datetime import datetime
            self.clock_var.set(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            self.after(1000, self._tick_clock)
        except Exception:
            pass

    # ---------- Navigation ----------

    def _clear_content(self):
        """Destroy the current content frame and create a new one."""
        for child in self.content.winfo_children():
            try:
                child.destroy()
            except Exception:
                pass
        self._current_screen = None

    def _show_dashboard(self):
        """Show the dashboard home panel."""
        self._clear_content()
        try:
            from gui.inventory_screen import DashboardHomePanel
            DashboardHomePanel(self.content, self.user, self).pack(fill="both", expand=True)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load dashboard: {e}")

    def _show_inventory(self):
        """Show the inventory management screen."""
        self._clear_content()
        try:
            from gui.inventory_screen import InventoryScreen
            screen = InventoryScreen(self.content, self.user, self)
            screen.pack(fill="both", expand=True)
            self._current_screen = screen
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load inventory: {e}")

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
            self._current_screen = screen
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load sales screen: {e}")

    def _show_reports(self):
        """Show the reports screen."""
        self._clear_content()
        try:
            from gui.reports_screen import ReportsScreen
            screen = ReportsScreen(self.content, self)
            screen.pack(fill="both", expand=True)
            self._current_screen = screen
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load reports: {e}")

    def _show_users(self):
        """Show the user management screen."""
        self._clear_content()
        try:
            from gui.user_management import UserManagement
            screen = UserManagement(self.content, self)
            screen.pack(fill="both", expand=True)
            self._current_screen = screen
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load users: {e}")

    def _logout(self):
        """Log out the user and return to the login window."""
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
