"""
Report Manager - generates business reports and PDF exports.
"""
import os
from datetime import datetime, timedelta

from database.db_manager import DatabaseManager
from managers.sales_manager import SalesManager
import config


class ReportManager:
    """Generates business reports and exports them as PDFs."""

    def __init__(self):
        """Initialize the ReportManager."""
        self.db = DatabaseManager()
        self.sales_manager = SalesManager()

    def get_daily_report(self, date: str) -> dict:
        """Return a daily report: revenue, transactions, avg, top products."""
        try:
            revenue = self.sales_manager.get_revenue_for_date(date)
            count = self.sales_manager.get_sales_count_for_date(date)
            avg = (revenue / count) if count > 0 else 0.0
            top_products = self._get_top_products_for_date(date, limit=5)
            return {
                "type": "daily",
                "date": date,
                "date_label": f"Daily Report - {date}",
                "revenue": revenue,
                "transactions": count,
                "avg_sale": round(avg, 2),
                "top_products": top_products,
                "daily_breakdown": [
                    {
                        "date": date,
                        "revenue": revenue,
                        "transactions": count,
                        "avg_sale": round(avg, 2),
                    }
                ],
            }
        except Exception:
            return {
                "type": "daily",
                "date": date,
                "date_label": f"Daily Report - {date}",
                "revenue": 0.0,
                "transactions": 0,
                "avg_sale": 0.0,
                "top_products": [],
                "daily_breakdown": [],
            }

    def get_weekly_report(self, start_date: str) -> dict:
        """Return a weekly (7-day) report."""
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = start + timedelta(days=6)
            breakdown = self.sales_manager.get_daily_breakdown(start_date)
            total_rev = sum(day["revenue"] for day in breakdown)
            total_count = sum(day["transactions"] for day in breakdown)
            avg = (total_rev / total_count) if total_count > 0 else 0.0
            best = self._get_best_sellers(start_date, end.strftime("%Y-%m-%d"))
            return {
                "type": "weekly",
                "start_date": start_date,
                "end_date": end.strftime("%Y-%m-%d"),
                "date_label": f"Weekly Report - {start_date} to {end.strftime('%Y-%m-%d')}",
                "revenue": total_rev,
                "transactions": total_count,
                "avg_sale": round(avg, 2),
                "top_products": best,
                "daily_breakdown": breakdown,
            }
        except Exception:
            return {
                "type": "weekly",
                "start_date": start_date,
                "date_label": f"Weekly Report - {start_date}",
                "revenue": 0.0,
                "transactions": 0,
                "avg_sale": 0.0,
                "top_products": [],
                "daily_breakdown": [],
            }

    def get_best_sellers(self, limit: int = 10) -> list[dict]:
        """Return top selling products overall."""
        return self._get_top_products(limit=limit)

    def _get_top_products(self, limit: int = 10) -> list[dict]:
        """Return top selling products overall ordered by quantity."""
        try:
            rows = self.db.fetch_all(
                """
                SELECT product_name,
                       SUM(quantity) AS units_sold,
                       SUM(subtotal) AS revenue
                FROM sale_items
                GROUP BY product_id, product_name
                ORDER BY units_sold DESC
                LIMIT ?
                """,
                (limit,),
            )
            return [
                {
                    "product_name": r["product_name"],
                    "units_sold": int(r["units_sold"]),
                    "revenue": round(float(r["revenue"]), 2),
                }
                for r in rows
            ]
        except Exception:
            return []

    def _get_top_products_for_date(self, date: str, limit: int = 5) -> list[dict]:
        """Return top selling products on a specific date."""
        try:
            rows = self.db.fetch_all(
                """
                SELECT si.product_name,
                       SUM(si.quantity) AS units_sold,
                       SUM(si.subtotal) AS revenue
                FROM sale_items si
                JOIN sales s ON s.sale_id = si.sale_id
                WHERE DATE(s.sale_date) = ?
                GROUP BY si.product_id, si.product_name
                ORDER BY units_sold DESC
                LIMIT ?
                """,
                (date, limit),
            )
            return [
                {
                    "product_name": r["product_name"],
                    "units_sold": int(r["units_sold"]),
                    "revenue": round(float(r["revenue"]), 2),
                }
                for r in rows
            ]
        except Exception:
            return []

    def _get_best_sellers(self, start_date: str, end_date: str) -> list[dict]:
        """Return top sellers within date range."""
        try:
            rows = self.db.fetch_all(
                """
                SELECT si.product_name,
                       SUM(si.quantity) AS units_sold,
                       SUM(si.subtotal) AS revenue
                FROM sale_items si
                JOIN sales s ON s.sale_id = si.sale_id
                WHERE DATE(s.sale_date) >= ? AND DATE(s.sale_date) <= ?
                GROUP BY si.product_id, si.product_name
                ORDER BY units_sold DESC
                LIMIT 10
                """,
                (start_date, end_date),
            )
            return [
                {
                    "product_name": r["product_name"],
                    "units_sold": int(r["units_sold"]),
                    "revenue": round(float(r["revenue"]), 2),
                }
                for r in rows
            ]
        except Exception:
            return []

    def export_report_to_pdf(self, report_data: dict, filename: str = None) -> str:
        """Export a report to a PDF file in the exports/ directory.

        Returns the absolute file path.
        """
        try:
            from fpdf import FPDF  # local import to avoid hard dependency at startup
        except ImportError:
            raise RuntimeError(
                "fpdf2 is required for PDF export. Install via `pip install fpdf2`."
            )

        os.makedirs(config.EXPORT_DIR, exist_ok=True)
        if not filename:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            rtype = report_data.get("type", "report")
            filename = f"{rtype}_report_{ts}.pdf"
        if not filename.lower().endswith(".pdf"):
            filename += ".pdf"
        filepath = os.path.join(config.EXPORT_DIR, filename)

        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        # Title
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(26, 107, 58)
        pdf.cell(0, 10, config.SHOP_NAME, align="C", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(0, 6, config.SHOP_LOCATION, align="C", ln=True)
        pdf.ln(2)

        # Report title
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 10, report_data.get("date_label", "Sales Report"), align="C", ln=True)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(
            0,
            5,
            f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            align="C",
            ln=True,
        )
        pdf.ln(5)

        # Summary
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_fill_color(232, 245, 233)
        pdf.cell(0, 8, "Summary", ln=True, fill=True)
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(95, 7, f"Total Revenue: {config.CURRENCY} {report_data.get('revenue', 0):,.2f}")
        pdf.cell(95, 7, f"Transactions: {report_data.get('transactions', 0)}", ln=True)
        pdf.cell(95, 7, f"Avg Sale Value: {config.CURRENCY} {report_data.get('avg_sale', 0):,.2f}")
        pdf.ln(5)

        # Daily breakdown (weekly)
        breakdown = report_data.get("daily_breakdown") or []
        if len(breakdown) > 1:
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_fill_color(232, 245, 233)
            pdf.cell(0, 8, "Daily Breakdown", ln=True, fill=True)
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_fill_color(245, 245, 245)
            pdf.cell(50, 7, "Date", border=1, align="C", fill=True)
            pdf.cell(45, 7, "Revenue", border=1, align="C", fill=True)
            pdf.cell(45, 7, "Transactions", border=1, align="C", fill=True)
            pdf.cell(50, 7, "Avg Sale", border=1, align="C", fill=True, ln=True)
            pdf.set_font("Helvetica", "", 10)
            for row in breakdown:
                pdf.cell(50, 7, row.get("date", ""), border=1)
                pdf.cell(45, 7, f"{config.CURRENCY} {row.get('revenue', 0):,.2f}", border=1)
                pdf.cell(45, 7, str(row.get("transactions", 0)), border=1, align="C")
                pdf.cell(50, 7, f"{config.CURRENCY} {row.get('avg_sale', 0):,.2f}", border=1, ln=True)
            pdf.ln(3)

        # Best sellers
        best = report_data.get("top_products") or []
        if best:
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_fill_color(232, 245, 233)
            pdf.cell(0, 8, "Best Sellers", ln=True, fill=True)
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_fill_color(245, 245, 245)
            pdf.cell(10, 7, "#", border=1, align="C", fill=True)
            pdf.cell(95, 7, "Product", border=1, fill=True)
            pdf.cell(35, 7, "Units", border=1, align="C", fill=True)
            pdf.cell(50, 7, "Revenue", border=1, align="C", fill=True, ln=True)
            pdf.set_font("Helvetica", "", 10)
            for idx, p in enumerate(best, start=1):
                pdf.cell(10, 7, str(idx), border=1, align="C")
                pdf.cell(95, 7, p.get("product_name", ""), border=1)
                pdf.cell(35, 7, str(p.get("units_sold", 0)), border=1, align="C")
                pdf.cell(50, 7, f"{config.CURRENCY} {p.get('revenue', 0):,.2f}", border=1, ln=True)

        # Footer
        pdf.ln(8)
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(120, 120, 120)
        pdf.cell(0, 5, f"Generated by {config.APP_TITLE} v{config.APP_VERSION}", align="C", ln=True)
        pdf.cell(0, 5, "Thank you for using M-Duka POS System.", align="C", ln=True)

        pdf.output(filepath)
        return filepath

    def export_sales_to_pdf(self, sales: list, filepath: str = None) -> str:
        """Export a list of sales as a PDF file."""
        try:
            from fpdf import FPDF
        except ImportError:
            raise RuntimeError("fpdf2 is required for PDF export.")

        os.makedirs(config.EXPORT_DIR, exist_ok=True)
        if not filepath:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(config.EXPORT_DIR, f"sales_export_{ts}.pdf")

        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(26, 107, 58)
        pdf.cell(0, 10, config.SHOP_NAME, align="C", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 6, "Sales Export", align="C", ln=True)
        pdf.cell(0, 5, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", align="C", ln=True)
        pdf.ln(3)

        pdf.set_font("Helvetica", "B", 10)
        pdf.set_fill_color(232, 245, 233)
        pdf.cell(15, 7, "ID", border=1, fill=True)
        pdf.cell(40, 7, "Date", border=1, fill=True)
        pdf.cell(50, 7, "Cashier", border=1, fill=True)
        pdf.cell(35, 7, "Method", border=1, fill=True)
        pdf.cell(25, 7, "Tendered", border=1, fill=True)
        pdf.cell(25, 7, "Change", border=1, fill=True)
        pdf.cell(0, 7, "Total", border=1, fill=True, ln=True)
        pdf.set_font("Helvetica", "", 9)

        total_rev = 0.0
        for s in sales:
            pdf.cell(15, 6, str(s.get("sale_id", "")), border=1)
            pdf.cell(40, 6, str(s.get("sale_date", "")[:16]), border=1)
            pdf.cell(50, 6, str(s.get("cashier_name", ""))[:24], border=1)
            pdf.cell(35, 6, str(s.get("payment_method", "")), border=1)
            pdf.cell(25, 6, f"{float(s.get('amount_tendered', 0)):,.0f}", border=1)
            pdf.cell(25, 6, f"{float(s.get('change_due', 0)):,.0f}", border=1)
            pdf.cell(0, 6, f"{config.CURRENCY} {float(s.get('total_amount', 0)):,.2f}", border=1, ln=True)
            total_rev += float(s.get("total_amount", 0))

        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, f"GRAND TOTAL: {config.CURRENCY} {total_rev:,.2f}", align="R", ln=True)

        pdf.output(filepath)
        return filepath
