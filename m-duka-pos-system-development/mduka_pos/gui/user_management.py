"""
User Management - simple admin UI to manage cashier and admin accounts.
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from database.db_manager import DatabaseManager
from managers.auth_manager import AuthManager
import config


class UserManagement(tk.Frame):
    """Manage users: list, add, edit, delete, change password."""

    def __init__(self, parent, dashboard=None):
        super().__init__(parent, bg=config.THEME_BG)
        self.dashboard = dashboard
        self.db = DatabaseManager()
        self.auth = AuthManager()

        header = ttk.Frame(self)
        header.pack(fill="x", pady=8, padx=8)
        ttk.Label(header, text="User Management", style="Title.TLabel").pack(side="left")

        btns = ttk.Frame(header)
        btns.pack(side="right")
        ttk.Button(btns, text="Add User", style="Primary.TButton", command=self._add_user).pack(side="left", padx=4)
        ttk.Button(btns, text="Edit", command=self._edit_user).pack(side="left", padx=4)
        ttk.Button(btns, text="Change Password", command=self._change_password).pack(side="left", padx=4)
        ttk.Button(btns, text="Delete", style="Danger.TButton", command=self._delete_user).pack(side="left", padx=4)

        # Treeview
        cols = ("user_id", "username", "role", "full_name", "created_at")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=12)
        for c in cols:
            self.tree.heading(c, text=c.title())
            self.tree.column(c, width=120, anchor="w")
        self.tree.column("user_id", width=60, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=8, pady=(0,8))

        self._refresh()

    def _refresh(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        rows = self.db.fetch_all("SELECT user_id, username, role, full_name, created_at FROM users ORDER BY user_id")
        for r in rows:
            self.tree.insert("", "end", iid=str(r["user_id"]), values=(r["user_id"], r["username"], r["role"], r["full_name"], r["created_at"]))

    def _add_user(self):
        dlg = UserDialog(self, title="Add User")
        if not dlg.result:
            return
        username, full_name, role, password = dlg.result
        try:
            pw_hash = self.auth.hash_password(password)
            now = __import__('datetime').datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.db.insert('users', {'username': username, 'password_hash': pw_hash, 'role': role, 'full_name': full_name, 'created_at': now})
            messagebox.showinfo('Success', f'User {username} created.', parent=self)
            self._refresh()
        except Exception as e:
            messagebox.showerror('Error', f'Failed to create user: {e}', parent=self)

    def _edit_user(self):
        sel = self.tree.focus()
        if not sel:
            messagebox.showinfo('Select User', 'Please select a user to edit.', parent=self)
            return
        row = self.db.fetch_one('SELECT user_id, username, role, full_name FROM users WHERE user_id=?', (int(sel),))
        if not row:
            messagebox.showerror('Error', 'User not found.', parent=self)
            return
        dlg = UserDialog(self, title='Edit User', username=row['username'], full_name=row['full_name'], role=row['role'], ask_password=False)
        if not dlg.result:
            return
        username, full_name, role, _ = dlg.result
        try:
            self.db.update('users', {'username': username, 'role': role, 'full_name': full_name}, 'user_id = ?', (int(sel),))
            messagebox.showinfo('Success', f'User updated.', parent=self)
            self._refresh()
        except Exception as e:
            messagebox.showerror('Error', f'Failed to update user: {e}', parent=self)

    def _change_password(self):
        sel = self.tree.focus()
        if not sel:
            messagebox.showinfo('Select User', 'Please select a user.', parent=self)
            return
        pwd = simpledialog.askstring('New Password', 'Enter new password for the user:', parent=self, show='*')
        if not pwd:
            return
        try:
            pw_hash = self.auth.hash_password(pwd)
            self.db.update('users', {'password_hash': pw_hash}, 'user_id = ?', (int(sel),))
            messagebox.showinfo('Success', 'Password updated.', parent=self)
        except Exception as e:
            messagebox.showerror('Error', f'Failed to change password: {e}', parent=self)

    def _delete_user(self):
        sel = self.tree.focus()
        if not sel:
            messagebox.showinfo('Select User', 'Please select a user to delete.', parent=self)
            return
        if not messagebox.askyesno('Confirm', 'Delete selected user?', parent=self):
            return
        try:
            self.db.delete('users', 'user_id = ?', (int(sel),))
            messagebox.showinfo('Deleted', 'User deleted.', parent=self)
            self._refresh()
        except Exception as e:
            messagebox.showerror('Error', f'Failed to delete user: {e}', parent=self)


class UserDialog(tk.Toplevel):
    def __init__(self, parent, title='User', username='', full_name='', role='cashier', ask_password=True):
        super().__init__(parent)
        self.parent = parent
        self.title(title)
        self.resizable(False, False)
        self.result = None

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill='both', expand=True)

        ttk.Label(frm, text='Username:').grid(row=0, column=0, sticky='w')
        self.username_var = tk.StringVar(value=username)
        ttk.Entry(frm, textvariable=self.username_var).grid(row=0, column=1, sticky='ew')

        ttk.Label(frm, text='Full name:').grid(row=1, column=0, sticky='w')
        self.full_var = tk.StringVar(value=full_name)
        ttk.Entry(frm, textvariable=self.full_var).grid(row=1, column=1, sticky='ew')

        ttk.Label(frm, text='Role:').grid(row=2, column=0, sticky='w')
        self.role_var = tk.StringVar(value=role)
        ttk.Combobox(frm, textvariable=self.role_var, values=['admin','cashier'], state='readonly').grid(row=2, column=1, sticky='ew')

        self.pw_var = tk.StringVar()
        if ask_password:
            ttk.Label(frm, text='Password:').grid(row=3, column=0, sticky='w')
            ttk.Entry(frm, textvariable=self.pw_var, show='*').grid(row=3, column=1, sticky='ew')

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, columnspan=2, pady=(8,0))
        ttk.Button(btns, text='OK', command=self._ok).pack(side='left', padx=4)
        ttk.Button(btns, text='Cancel', command=self._cancel).pack(side='left')

        self.columnconfigure(0, weight=1)
        frm.columnconfigure(1, weight=1)
        self.grab_set()
        self.wait_window()

    def _ok(self):
        username = self.username_var.get().strip()
        full = self.full_var.get().strip()
        role = self.role_var.get().strip()
        pw = self.pw_var.get()
        if not username or not full or not role:
            messagebox.showerror('Validation', 'Please fill required fields.', parent=self)
            return
        self.result = (username, full, role, pw)
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()
