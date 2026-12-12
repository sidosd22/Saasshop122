"""
Analytics, Accounting Summaries, and Document Export Service
"""
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from frigo_gestion_pro.app.business.accounting import AccountingEngine, FinancialSummary
from frigo_gestion_pro.app.business.occupancy import OccupancyCalculator
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.reports.excel_exporter import ExcelExporter
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator
from frigo_gestion_pro.app.repositories.chamber_repository import ChamberRepository
from frigo_gestion_pro.app.repositories.customer_repository import CustomerRepository
from frigo_gestion_pro.app.repositories.expense_repository import ExpenseRepository
from frigo_gestion_pro.app.repositories.invoice_repository import InvoiceRepository
from frigo_gestion_pro.app.repositories.payment_repository import PaymentRepository
from frigo_gestion_pro.app.repositories.settings_repository import SettingsRepository
from frigo_gestion_pro.app.repositories.storage_repository import StorageRepository
from frigo_gestion_pro.app.models.hr import SalaryPayment
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission


class ReportService:
    """Provides consolidated business metrics, financial statements, and document exports."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.invoice_repo = InvoiceRepository()
        self.payment_repo = PaymentRepository()
        self.expense_repo = ExpenseRepository()
        self.storage_repo = StorageRepository()
        self.chamber_repo = ChamberRepository()
        self.customer_repo = CustomerRepository()
        self.settings_repo = SettingsRepository()
        self.pdf_gen = PDFReportGenerator()

    @staticmethod
    def _operating_expense_dicts(expenses):
        """Exclude payroll expense rows because payroll is supplied separately."""
        payroll_categories = {"SALAIRES", "SALARY", "PAYROLL", "PAIE"}
        return [
            e.to_dict()
            for e in expenses
            if str(getattr(e, "category", "")).upper() not in payroll_categories
        ]

    @staticmethod
    def _salary_payment_dicts(session, start_date=None, end_date=None):
        query = select(SalaryPayment)
        if start_date:
            query = query.where(SalaryPayment.payment_date >= start_date)
        if end_date:
            query = query.where(SalaryPayment.payment_date <= end_date)
        rows = session.execute(query).scalars().all()
        return [row.to_dict() for row in rows]

    @require_permission(Permissions.REPORTS_VIEW)
    def get_kpi_dashboard_metrics(self) -> Dict[str, Any]:
        """Aggregates real-time KPIs for the main executive dashboard."""
        with self.db.session_scope() as session:
            customers = self.customer_repo.get_all(session)
            chambers = self.chamber_repo.get_all(session)
            active_batches = self.storage_repo.get_active_batches(session)
            invoices = self.invoice_repo.get_all(session)
            payments = self.payment_repo.get_all(session)
            expenses = self.expense_repo.get_all(session)

            # Chamber capacity
            total_capacity_kg = sum(
                (Decimal(str(c.capacity_kg)) for c in chambers),
                Decimal("0.0"),
            )
            stored_weight_kg = sum(b.remaining_weight_kg for b in active_batches)
            stored_boxes = sum(b.remaining_box_count for b in active_batches)
            occupancy_pct = (
                (stored_weight_kg / total_capacity_kg * Decimal("100.0")).quantize(Decimal("0.1"))
                if total_capacity_kg > 0
                else Decimal("0.0")
            )

            # Financials
            inv_dicts = [i.to_dict() for i in invoices]
            pay_dicts = [p.to_dict() for p in payments]
            exp_dicts = self._operating_expense_dicts(expenses)
            salary_dicts = self._salary_payment_dicts(session)

            fin_summary = AccountingEngine.compute_financial_summary(
                inv_dicts, pay_dicts, exp_dicts, salary_dicts
            )

            # Today's activity
            today = date.today()
            today_entries = len(self.storage_repo.get_batches_entered_on(session, today))

            return {
                "total_customers": len(customers),
                "total_chambers": len(chambers),
                "total_capacity_kg": float(total_capacity_kg),
                "stored_weight_kg": float(stored_weight_kg),
                "stored_boxes": stored_boxes,
                "occupancy_rate_percentage": float(occupancy_pct),
                "active_lots_count": len(active_batches),
                "today_entries_count": today_entries,
                "total_invoiced_revenue": float(fin_summary.total_invoiced_revenue),
                "total_collected_payments": float(fin_summary.total_collected_payments),
                "total_outstanding_receivables": float(fin_summary.total_outstanding_receivables),
                "total_expenses": float(fin_summary.total_expenses),
                "total_salaries_paid": float(fin_summary.total_salaries_paid),
                "net_profit": float(fin_summary.net_profit),
            }

    @require_permission(Permissions.ACCOUNTING_VIEW)
    def get_financial_summary(
        self, start_date: Optional[date] = None, end_date: Optional[date] = None
    ) -> FinancialSummary:
        with self.db.session_scope() as session:
            range_end = end_date or date.today()
            if start_date is not None or end_date is not None:
                range_start = start_date or date.min
                invoices = self.invoice_repo.get_by_date_range(session, range_start, range_end)
                payments = self.payment_repo.get_by_date_range(session, range_start, range_end)
                expenses = self.expense_repo.get_by_date_range(session, range_start, range_end)
            else:
                invoices = self.invoice_repo.get_all(session)
                payments = self.payment_repo.get_all(session)
                expenses = self.expense_repo.get_all(session)

            period_summary = AccountingEngine.compute_financial_summary(
                [i.to_dict() for i in invoices],
                [p.to_dict() for p in payments],
                self._operating_expense_dicts(expenses),
                self._salary_payment_dicts(session, start_date, end_date),
            )

            # Receivables are a balance as of the report end date, not merely
            # period invoices minus period receipts. Include older open invoices
            # and only payments received by that date to avoid negative or
            # misleading period receivable totals.
            balance_invoices = self.invoice_repo.get_by_date_range(session, date.min, range_end)
            balance_payments = self.payment_repo.get_by_date_range(session, date.min, range_end)
            receivable_balance = AccountingEngine.calculate_customer_balance(
                [invoice.to_dict() for invoice in balance_invoices],
                [payment.to_dict() for payment in balance_payments],
            )
            return replace(period_summary, total_outstanding_receivables=receivable_balance)

    @require_permission(Permissions.REPORTS_EXPORT)
    def export_inventory_to_excel(self, output_path: str) -> str:
        with self.db.session_scope() as session:
            batches = self.storage_repo.get_active_batches(session)
            batches_data = []
            for b in batches:
                batches_data.append({
                    "batch_number": b.batch_number,
                    "customer_name": b.customer.name,
                    "product_name": b.product.name,
                    "chamber_code": b.chamber.code,
                    "entry_date": b.entry_date,
                    "initial_weight_kg": float(b.initial_weight_kg),
                    "remaining_weight_kg": float(b.remaining_weight_kg),
                    "remaining_box_count": b.remaining_box_count,
                    "unit_price": float(b.unit_price),
                    "freinte_percentage": float(b.freinte_percentage),
                    "status": b.status,
                })
            return ExcelExporter.export_batches(batches_data, output_path)

    @require_permission(Permissions.REPORTS_EXPORT)
    def export_financial_statement_pdf(self, output_path: str) -> str:
        summary = self.get_financial_summary()
        company_info = self.settings_repo.get_all_as_dict(self.db.get_session())
        return self.pdf_gen.generate_financial_statement(summary, output_path, company_info)
