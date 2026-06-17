"""
Login Window - the entry screen for the M-Duka POS application.
"""
import tkinter as tk
from tkinter import ttk

from managers.auth_manager import AuthManager
import config
from gui.theme import apply_theme


class LoginWindow(tk.Toplevel):
    """Login window with username/password and failed attempt lockout."""

    def __init__(self, parent):
        """Initialize the LoginWindow."""
        super().__init__(parent)
        self.parent = parent
        self.auth = AuthManager()

        self.title(f"{config.APP_TITLE} - Login")
        self.geometry(config.LOGIN_WINDOW_SIZE)
        self.resizable(False, False)
        self.configure(background=config.THEME_BG)

        apply_theme(self)

        # Center window
        self._center_window()

        # Icon / brand color frame
        self._build_ui()
        self._bring_to_front()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Bind Enter key to login
        self.bind("<Return>", lambda e: self._attempt_login())

    def _center_window(self):
        """Center the window on the screen."""
        self.update_idletasks()
        w = 420
        h = 360
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw // 2) - (w // 2)
        y = (sh // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build_ui(self):
        """Build the login UI."""
        # Top brand band
        brand = tk.Frame(self, bg=config.THEME_PRIMARY, height=70)
        brand.pack(fill="x")
        brand.pack_propagate(False)
        tk.Label(
            brand,
            text=config.SHOP_NAME,
            font=("Segoe UI", 18, "bold"),
            fg="#ffffff",
            bg=config.THEME_PRIMARY,
        ).pack(expand=True)

        # Form container
        form = ttk.Frame(self, padding=(26, 16))
        form.pack(fill="both", expand=True)

        ttk.Label(form, text="Sign in to continue", style="Subtitle.TLabel").pack(
            pady=(0, 10)
        )

        # Username
        ttk.Label(form, text="Username:").pack(anchor="w")
        self.username_var = tk.StringVar()
        self.username_entry = ttk.Entry(form, textvariable=self.username_var, width=30)
        self.username_entry.pack(fill="x", pady=(2, 6))
        self.username_entry.focus()

        # Password
        ttk.Label(form, text="Password:").pack(anchor="w")
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(
            form, textvariable=self.password_var, show="*", width=30
        )
        self.password_entry.pack(fill="x", pady=(2, 6))

        # Error label
        self.error_var = tk.StringVar()
        self.error_label = ttk.Label(
            form, textvariable=self.error_var, foreground=config.THEME_ACCENT
        )
        self.error_label.pack(pady=(2, 4))

        # Login button
        self.login_btn = tk.Button(
            form,
            text="LOGIN",
            command=self._attempt_login,
            bg=config.THEME_PRIMARY,
            fg="#ffffff",
            activebackground="#0f4d29",
            activeforeground="#ffffff",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            bd=0,
            height=2,
            cursor="hand2",
        )
        self.login_btn.pack(fill="x", pady=(4, 0))

        # Update lockout state on launch
        self._refresh_lockout_state()

    def _refresh_lockout_state(self):
        """Disable login button and show message if locked."""
        if self.auth.is_locked():
            self.login_btn.configure(state="disabled")
            self.error_var.set("Account locked. Contact admin.")

    def _bring_to_front(self):
        """Make sure the login window is visible when the app starts."""
        try:
            self.deiconify()
            self.lift()
            self.focus_force()
            self.attributes("-topmost", True)
            self.after(150, lambda: self.attributes("-topmost", False))
        except Exception:
            pass

    def _attempt_login(self):
        """Validate and attempt login."""
        if self.auth.is_locked():
            self.error_var.set("Account locked. Contact admin.")
            return
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if not username or not password:
            self.error_var.set("Please enter username and password.")
            return
        user = self.auth.login(username, password)
        if user:
            self.error_var.set("")
            self._open_dashboard(user)
        else:
            remaining = config.MAX_LOGIN_ATTEMPTS - self.auth.get_attempts()
            if self.auth.is_locked():
                self.error_var.set("Account locked. Contact admin.")
                self.login_btn.configure(state="disabled")
            else:
                self.error_var.set(
                    f"Invalid credentials. {remaining} attempt(s) left."
                )

    def _open_dashboard(self, user):
        """Open the appropriate dashboard for the user role."""
        self.withdraw()
        try:
            if user.is_admin():
                from gui.admin_dashboard import AdminDashboard
                AdminDashboard(self.parent, user, on_logout=self._on_logout)
            else:
                from gui.cashier_dashboard import CashierDashboard
                CashierDashboard(self.parent, user, on_logout=self._on_logout)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Error", f"Failed to open dashboard: {e}")
            self.deiconify()

    def _on_logout(self):
        """Handle logout by destroying all child dashboards and returning to login."""
        # Destroy all open toplevels (dashboards)
        for child in self.parent.winfo_children():
            if isinstance(child, tk.Toplevel) and child is not self:
                try:
                    child.destroy()
                except Exception:
                    pass
        self.deiconify()
        self.username_var.set("")
        self.password_var.set("")
        self.error_var.set("")
        self.auth.logout()
        self._refresh_lockout_state()

    def _on_close(self):
        """Shut down the entire application."""
        try:
            self.parent.destroy()
        except Exception:
            pass
