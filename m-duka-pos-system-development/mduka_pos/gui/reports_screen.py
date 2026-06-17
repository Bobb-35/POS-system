"""
Reports Screen - generates daily/weekly reports and exports them to PDF.
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from datetime import datetime

from managers.report_manager import ReportManager
from gui.theme import apply_theme, format_money
import config


class ReportsScreen(tk.Frame):
    """Reports screen with daily/weekly selectors and PDF export."""

    def __init__(self, parent, dashboard=None):
        """Initialize the reports screen."""
        super().__init__(parent, bg=config.THEME_BG)
        self.dashboard = dashboard
        self.report_manager = ReportManager()
        self.report_type = tk.StringVar(value="daily")
        latest_sale_date = self.report_manager.sales_manager.get_latest_sale_date()
        self.date_var = tk.StringVar(
            value=latest_sale_date or datetime.now().strftime("%Y-%m-%d")
        )

        self._build_ui()
        self.after(0, self._generate_report)

    def _build_ui(self):
        """Build the reports UI."""
        # Top controls
        controls = ttk.LabelFrame(self, text="Report Options", padding=10)
        controls.pack(fill="x", padx=14, pady=10)

        ttk.Label(controls, text="Report Type:").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(
            controls,
            text="Daily",
            variable=self.report_type,
            value="daily",
            command=self._on_type_change,
        ).grid(row=0, column=1, padx=(10, 6), sticky="w")
        ttk.Radiobutton(
            controls,
            text="Weekly",
            variable=self.report_type,
            value="weekly",
            command=self._on_type_change,
        ).grid(row=0, column=2, sticky="w")

        ttk.Label(controls, text="Date (YYYY-MM-DD):").grid(
            row=0, column=3, padx=(20, 6), sticky="w"
        )
        ttk.Entry(controls, textvariable=self.date_var, width=14).grid(
            row=0, column=4, sticky="w"
        )
        ttk.Button(
            controls,
            text="Today",
            style="Secondary.TButton",
            command=lambda: self.date_var.set(datetime.now().strftime("%Y-%m-%d")),
        ).grid(row=0, column=5, padx=(4, 0))

        ttk.Button(
            controls,
            text="Generate Report",
            style="Primary.TButton",
            command=self._generate_report,
        ).grid(row=0, column=6, padx=(20, 0))

        ttk.Button(
            controls,
            text="Export to PDF",
            style="Primary.TButton",
            command=self._export_pdf,
        ).grid(row=0, column=7, padx=(8, 0))

        # Results area
        self.results = ttk.Frame(self)
        self.results.pack(fill="both", expand=True, padx=14, pady=(4, 14))

        # Summary cards
        self.summary = ttk.Frame(self.results)
        self.summary.pack(fill="x")

        self.card_rev = self._make_card(self.summary, "Total Revenue", format_money(0))
        self.card_rev.pack(side="left", fill="both", expand=True, padx=(0, 6))

        self.card_trans = self._make_card(self.summary, "Transactions", "0")
        self.card_trans.pack(side="left", fill="both", expand=True, padx=6)

        self.card_avg = self._make_card(self.summary, "Avg Sale Value", format_money(0))
        self.card_avg.pack(side="left", fill="both", expand=True, padx=(6, 0))

        # Body: best sellers + breakdown
        self.body = ttk.Frame(self.results)
        self.body.pack(fill="both", expand=True, pady=(10, 0))

        # Best sellers
        best_frame = ttk.LabelFrame(self.body, text="Best Sellers", padding=6)
        best_frame.pack(side="top", fill="both", expand=True)
        cols = ("rank", "name", "units", "revenue")
        headers = ("Rank", "Product", "Units Sold", "Revenue")
        widths = (50, 250, 80, 110)
        self.best_tree = ttk.Treeview(best_frame, columns=cols, show="headings", height=8)
        for c, h, w in zip(cols, headers, widths):
            self.best_tree.heading(c, text=h)
            self.best_tree.column(c, width=w, anchor="w")
        self.best_tree.column("rank", anchor="center")
        self.best_tree.column("units", anchor="e")
        self.best_tree.column("revenue", anchor="e")
        self.best_tree.pack(fill="both", expand=True)

        # Breakdown (visible for weekly)
        self.breakdown_frame = ttk.LabelFrame(
            self.body, text="Daily Breakdown", padding=6
        )
        cols = ("date", "revenue", "trans", "avg")
        headers = ("Date", "Revenue", "Transactions", "Avg Sale")
        widths = (100, 120, 100, 120)
        self.breakdown_tree = ttk.Treeview(
            self.breakdown_frame, columns=cols, show="headings", height=6
        )
        for c, h, w in zip(cols, headers, widths):
            self.breakdown_tree.heading(c, text=h)
            self.breakdown_tree.column(c, width=w, anchor="w")
        self.breakdown_tree.column("revenue", anchor="e")
        self.breakdown_tree.column("trans", anchor="center")
        self.breakdown_tree.column("avg", anchor="e")
        self.breakdown_tree.pack(fill="both", expand=True)

        # Status bar
        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(
            self,
            textvariable=self.status_var,
            foreground="#666666",
            font=("Segoe UI", 9, "italic"),
        ).pack(anchor="w", padx=14, pady=(0, 6))

        # Hold current report data for export
        self._current_report = None

    def _make_card(self, parent, title: str, value: str) -> ttk.Frame:
        """Create a summary card."""
        card = ttk.Frame(parent, style="Card.TFrame", padding=14)
        ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w")
        card.value_label = tk.Label(
            card,
            text=value,
            font=("Segoe UI", 20, "bold"),
            fg=config.THEME_PRIMARY,
            bg=config.THEME_WHITE,
        )
        card.value_label.pack(anchor="w", pady=(6, 0))
        return card

    def _on_type_change(self):
        """Hook for when the report type changes."""
        pass

    def _validate_date(self) -> str:
        """Validate the date string from the entry."""
        ds = self.date_var.get().strip()
        try:
            datetime.strptime(ds, "%Y-%m-%d")
            return ds
        except ValueError:
            raise ValueError("Please enter a valid date in YYYY-MM-DD format.")

    def _generate_report(self):
        """Generate a daily or weekly report and display results."""
        try:
            ds = self._validate_date()
        except ValueError as ve:
            messagebox.showerror("Invalid Date", str(ve), parent=self)
            return
        try:
            if self.report_type.get() == "daily":
                report = self.report_manager.get_daily_report(ds)
                self._show_report(report, show_breakdown=False)
            else:
                report = self.report_manager.get_weekly_report(ds)
                self._show_report(report, show_breakdown=True)
            self._current_report = report
            self.status_var.set(
                f"Report generated for {report.get('date_label', '')}."
            )
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to generate report: {e}",
                parent=self,
            )

    def _show_report(self, report: dict, show_breakdown: bool):
        """Populate the UI with report data."""
        # Cards
        self.card_rev.value_label.configure(text=format_money(report.get("revenue", 0)))
        self.card_trans.value_label.configure(text=str(report.get("transactions", 0)))
        self.card_avg.value_label.configure(text=format_money(report.get("avg_sale", 0)))

        # Best sellers
        self.best_tree.delete(*self.best_tree.get_children())
        for idx, p in enumerate(report.get("top_products", []), start=1):
            self.best_tree.insert(
                "",
                "end",
                values=(
                    idx,
                    p.get("product_name", ""),
                    p.get("units_sold", 0),
                    format_money(p.get("revenue", 0)),
                ),
            )

        # Breakdown
        self.breakdown_tree.delete(*self.breakdown_tree.get_children())
        breakdown = report.get("daily_breakdown", [])
        for row in breakdown:
            self.breakdown_tree.insert(
                "",
                "end",
                values=(
                    row.get("date", ""),
                    format_money(row.get("revenue", 0)),
                    row.get("transactions", 0),
                    format_money(row.get("avg_sale", 0)),
                ),
            )
        if show_breakdown:
            self.breakdown_frame.pack(side="top", fill="both", expand=True, pady=(8, 0))
        else:
            self.breakdown_frame.pack_forget()

    def _export_pdf(self):
        """Export the current report to a PDF file."""
        if not self._current_report:
            messagebox.showinfo(
                "No Report",
                "Generate a report first before exporting to PDF.",
                parent=self,
            )
            return
        try:
            filepath = self.report_manager.export_report_to_pdf(self._current_report)
            self.status_var.set(f"Exported to {filepath}")
            messagebox.showinfo(
                "Export Successful",
                f"Report exported to:\n{filepath}",
                parent=self,
            )
        except Exception as e:
            messagebox.showerror(
                "Export Failed",
                f"Failed to export PDF: {e}",
                parent=self,
            )
