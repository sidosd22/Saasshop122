"""
Excel Exporter using OpenPyXL
Generates styled professional spreadsheets for inventory, transactions, customers, and financial audits.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from frigo_gestion_pro.app.utils.logger import logger
from frigo_gestion_pro.app.utils.helpers import currency_code


class ExcelExporter:
    """Exports structured business data to formatted Excel workbooks."""

    @staticmethod
    def _create_header_style():
        return {
            "fill": PatternFill(start_color="1A365D", end_color="1A365D", fill_type="solid"),
            "font": Font(name="Arial", size=10, bold=True, color="FFFFFF"),
            "alignment": Alignment(horizontal="center", vertical="center", wrap_text=True),
        }

    @classmethod
    def export_to_excel(
        cls,
        data: List[Dict[str, Any]],
        headers: List[str],
        output_path: str,
        sheet_name: str = "Sheet1",
    ) -> str:
        """Generic export method for views and data tables."""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = sheet_name[:31]

        ws.append(headers)
        header_style = cls._create_header_style()
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_style["fill"]
            cell.font = header_style["font"]
            cell.alignment = header_style["alignment"]

        for row_item in data:
            row_vals = []
            for h in headers:
                val = row_item.get(h, "")
                if isinstance(val, (int, float)):
                    row_vals.append(val)
                else:
                    row_vals.append(str(val) if val is not None else "")
            ws.append(row_vals)

        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

        wb.save(output_path)
        logger.info(f"Data exported to Excel: {output_path}")
        return output_path

    @classmethod
    def export_batches(cls, batches_data: List[Dict[str, Any]], output_path: str, currency: Optional[str] = None) -> str:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Lots en Stockage"

        headers = [
            "N° Lot",
            "Client",
            "Produit",
            "Chambre",
            "Date Entrée",
            "Poids Initial (kg)",
            "Poids Restant (kg)",
            "Caisses Restantes",
            f"Prix Unit. ({currency or currency_code()})",
            "Freinte (%)",
            "Statut",
        ]
        ws.append(headers)

        header_style = cls._create_header_style()
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_style["fill"]
            cell.font = header_style["font"]
            cell.alignment = header_style["alignment"]

        for row_idx, b in enumerate(batches_data, start=2):
            ws.append([
                b.get("batch_number", ""),
                b.get("customer_name", ""),
                b.get("product_name", ""),
                b.get("chamber_code", ""),
                str(b.get("entry_date", "")),
                float(b.get("initial_weight_kg", 0.0)),
                float(b.get("remaining_weight_kg", 0.0)),
                int(b.get("remaining_box_count", 0)),
                float(b.get("unit_price", 0.0)),
                float(b.get("freinte_percentage", 0.0)),
                b.get("status", ""),
            ])

        # Auto-adjust column widths
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

        wb.save(output_path)
        logger.info(f"Excel inventory exported to: {output_path}")
        return output_path

    @classmethod
    def export_financial_ledger(cls, transactions: List[Dict[str, Any]], output_path: str, currency: Optional[str] = None) -> str:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Journal Comptable"

        headers = [
            "Date",
            "Type",
            "N° Référence",
            "Client / Tiers",
            f"Montant ({currency or currency_code()})",
            "Description",
        ]
        ws.append(headers)

        header_style = cls._create_header_style()
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_style["fill"]
            cell.font = header_style["font"]
            cell.alignment = header_style["alignment"]

        for row_idx, t in enumerate(transactions, start=2):
            ws.append([
                str(t.get("transaction_date", "")),
                t.get("transaction_type", ""),
                t.get("reference_number", ""),
                t.get("customer_name", "N/A"),
                float(t.get("amount", 0.0)),
                t.get("description", ""),
            ])

        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

        wb.save(output_path)
        logger.info(f"Financial ledger exported to: {output_path}")
        return output_path
