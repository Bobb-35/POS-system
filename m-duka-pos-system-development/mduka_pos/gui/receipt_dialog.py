"""
Receipt Dialog - displays a formatted receipt in a printable dialog.
"""
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk
import subprocess
import sys

from models.sale import Sale
import config
from gui.theme import apply_theme


class ReceiptDialog(tk.Toplevel):
    """Receipt popup that renders the sale as a monospace printed receipt."""

    def __init__(self, parent, sale: Sale, on_close=None):
        """Initialize the dialog with a Sale object."""
        super().__init__(parent)
        self.parent = parent
        self.sale = sale
        self.on_close = on_close

        self.title(f"Receipt RCP-{self._format_id(sale.sale_id)}")
        self.geometry(config.RECEIPT_DIALOG_SIZE)
        self.resizable(False, False)
        self.configure(background=config.THEME_BG)
        apply_theme(self)

        # Center relative to parent
        try:
            self.transient(parent)
            self.grab_set()
            self.update_idletasks()
            px = parent.winfo_rootx()
            py = parent.winfo_rooty()
            pw = parent.winfo_width()
            ph = parent.winfo_height()
            w = 420
            h = 550
            x = px + (pw // 2) - (w // 2)
            y = py + (ph // 2) - (h // 2)
            self.geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            pass

        self._build_ui()
        self.receipt_path = self._save_receipt(notify=False)
        self._bring_to_front()
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _format_id(self, sale_id) -> str:
        """Format sale_id as a zero-padded receipt number."""
        try:
            return f"{int(sale_id):06d}"
        except (TypeError, ValueError):
            return str(sale_id or "000000")

    def _build_ui(self):
        """Build the receipt dialog UI."""
        container = ttk.Frame(self, padding=10)
        container.pack(fill="both", expand=True)

        # Receipt text area
        receipt_frame = tk.Frame(container, bg="#ffffff", bd=1, relief="solid")
        receipt_frame.pack(fill="both", expand=True, pady=(0, 10))

        self.text = tk.Text(
            receipt_frame,
            font=("Courier", 10),
            bg="#ffffff",
            fg="#000000",
            wrap="none",
            padx=12,
            pady=12,
            highlightthickness=0,
            bd=0,
        )
        self.text.pack(fill="both", expand=True)
        self.text.configure(state="disabled")

        self._render_receipt()

        # Buttons
        btns = ttk.Frame(container)
        btns.pack(fill="x")
        ttk.Button(
            btns,
            text="Print Receipt",
            style="Primary.TButton",
            command=self._print_receipt,
        ).pack(side="right", padx=(0, 8))
        ttk.Button(
            btns,
            text="Close",
            style="Secondary.TButton",
            command=self._close,
        ).pack(side="right")

    def _render_receipt(self):
        """Render the formatted receipt into the text widget."""
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")

        sale = self.sale
        lines = []
        lines.append(self._center(config.SHOP_NAME))
        lines.append(self._center(config.SHOP_LOCATION))
        lines.append(self._center(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        lines.append("")
        lines.append(f"Receipt #: RCP-{self._format_id(sale.sale_id)}")
        lines.append(f"Cashier  : {sale.cashier_name}")
        lines.append("-" * 42)
        lines.append(f"{'Item':<20}{'Qty':>5}{'Price':>8}{'Sub':>9}")
        lines.append("-" * 42)
        for item in sale.items:
            name = (item.product_name[:19] + " ") if len(item.product_name) > 19 else item.product_name.ljust(20)
            lines.append(
                f"{name}{item.quantity:>5}{config.CURRENCY} {item.unit_price:>6.2f}{config.CURRENCY} {item.calculate_subtotal():>7.2f}"
            )
        lines.append("-" * 42)
        lines.append(f"{'TOTAL':<30}{config.CURRENCY} {sale.calculate_total():>10.2f}")
        lines.append(f"Payment : {sale.payment_method}")
        lines.append(f"Tendered: {config.CURRENCY} {sale.amount_tendered:,.2f}")
        lines.append(f"Change  : {config.CURRENCY} {sale.calculate_change():,.2f}")
        lines.append("")
        lines.append(self._center("Thank you for shopping at M-Duka!"))
        lines.append(self._center("Asante kwa kununua!"))

        self.text.insert("1.0", "\n".join(lines))
        self.text.configure(state="disabled")

    def _center(self, text: str) -> str:
        """Center a line of text within the receipt width."""
        width = 42
        text = text[:width]
        pad = (width - len(text)) // 2
        return (" " * pad) + text

    def _bring_to_front(self):
        """Make sure the receipt dialog is visible after it opens."""
        try:
            self.deiconify()
            self.lift()
            self.focus_force()
            self.attributes("-topmost", True)
            self.after(150, lambda: self.attributes("-topmost", False))
        except Exception:
            pass

    def _print_receipt(self):
        """Print the saved receipt file, or save one first if needed."""
        path = self.receipt_path or self._save_receipt(notify=False)
        if not path:
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(path, "print")
            else:
                subprocess.Popen(["lp", path])
        except Exception:
            self._save_receipt(notify=True)

    def _save_receipt(self, notify: bool = False):
        """Write the receipt text to disk and optionally show a confirmation."""
        try:
            os.makedirs(config.RECEIPTS_DIR, exist_ok=True)
            fname = f"receipt_RCP-{self._format_id(self.sale.sale_id)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            fpath = os.path.join(config.RECEIPTS_DIR, fname)
            content = self.text.get("1.0", "end")
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)
            self.receipt_path = fpath
            if notify:
                from tkinter import messagebox
                messagebox.showinfo(
                    "Receipt Saved",
                    f"Receipt saved to:\n{fpath}",
                    parent=self,
                )
            return fpath
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror(
                "Error", f"Failed to save receipt: {e}", parent=self
            )
            return None

    def _close(self):
        """Close the dialog and notify parent."""
        if self.on_close:
            try:
                self.on_close()
            except Exception:
                pass
        self.destroy()
