"""
Accounting and Financial Ledger Engine
Provides both Accrual and Cash Basis metrics derived strictly from authoritative database records.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, List, Optional
from frigo_gestion_pro.app.models.expense import Expense
from frigo_gestion_pro.app.models.invoice import Invoice, InvoiceStatus
from frigo_gestion_pro.app.models.payment import Payment


@dataclass(frozen=True)
class FinancialSummary:
    total_invoiced_revenue: Decimal
    total_collected_payments: Decimal
    total_expenses: Decimal
    total_outstanding_receivables: Decimal
    net_profit_accrual: Decimal  # Invoiced Revenue - Expenses - Salaries
    net_profit_cash_basis: Decimal  # Collected Payments - Expenses - Salaries
    total_tax_collected: Decimal = Decimal("0.00")
    total_salaries_paid: Decimal = Decimal("0.00")
    net_profit: Decimal = Decimal("0.00")  # Tax-excluded accrual operating result
    net_sales_revenue: Decimal = Decimal("0.00")
    cash_sales_revenue: Decimal = Decimal("0.00")
    unallocated_customer_deposits: Decimal = Decimal("0.00")

    @property
    def total_invoiced(self) -> Decimal:
        return self.total_invoiced_revenue

    @property
    def total_collected(self) -> Decimal:
        return self.total_collected_payments

    @property
    def total_tax_invoiced(self) -> Decimal:
        """Invoice tax assessed for the period; legacy field name says collected."""
        return self.total_tax_collected

    @property
    def total_receivables(self) -> Decimal:
        return self.total_outstanding_receivables

    @property
    def total_salaries(self) -> Decimal:
        return self.total_salaries_paid

    @property
    def true_net_profit(self) -> Decimal:
        return self.net_profit

    def to_dict(self):
        return {
            "total_invoiced_revenue": self.total_invoiced_revenue,
            "total_collected_payments": self.total_collected_payments,
            "total_expenses": self.total_expenses,
            "total_salaries_paid": self.total_salaries_paid,
            "total_outstanding_receivables": self.total_outstanding_receivables,
            "total_tax_collected": self.total_tax_collected,
            "total_tax_invoiced": self.total_tax_invoiced,
            "net_profit_accrual": self.net_profit_accrual,
            "net_profit_cash_basis": self.net_profit_cash_basis,
            "net_profit": self.net_profit,
            "true_net_profit": self.net_profit,
            "net_sales_revenue": self.net_sales_revenue,
            "cash_sales_revenue": self.cash_sales_revenue,
            "unallocated_customer_deposits": self.unallocated_customer_deposits,
        }


class AccountingEngine:
    """Computes dynamic financial statements with strict Decimal precision."""

    @staticmethod
    def calculate_summary(invoices, payments, expenses, salary_payments=None) -> FinancialSummary:
        def _get(obj, key, default=0.0):
            if isinstance(obj, dict):
                return obj.get(key, default)
            return getattr(obj, key, default)

        rev_dec = Decimal("0.00")
        net_sales_dec = Decimal("0.00")
        tax_dec = Decimal("0.00")
        invoice_index = {}
        for inv in (invoices or []):
            st = str(_get(inv, "status", ""))
            if st in (InvoiceStatus.CANCELLED.value, "CANCELLED"):
                continue
            total = Decimal(str(_get(inv, "total_amount", 0.0) or 0))
            subtotal = Decimal(str(_get(inv, "subtotal", max(Decimal("0"), total - Decimal(str(_get(inv, "tax_amount", 0.0) or 0)))) or 0))
            tax_val = Decimal(str(_get(inv, "tax_amount", 0.0) or 0))
            rev_dec += total
            net_sales_dec += subtotal
            tax_dec += tax_val
            inv_id = _get(inv, "id", None)
            if inv_id is not None:
                invoice_index[inv_id] = (total, subtotal)

        paid_dec = Decimal("0.00")
        cash_sales_dec = Decimal("0.00")
        unallocated_dec = Decimal("0.00")
        for p in (payments or []):
            val = Decimal(str(_get(p, "amount", 0.0) or 0))
            paid_dec += val
            inv_id = _get(p, "invoice_id", None)
            if inv_id in invoice_index:
                inv_total, inv_subtotal = invoice_index[inv_id]
                if inv_total > 0:
                    cash_sales_dec += (val * inv_subtotal / inv_total)
            else:
                unallocated_dec += val

        exp_dec = Decimal("0.00")
        for e in (expenses or []):
            val = _get(e, "amount", 0.0)
            if val is not None:
                exp_dec += Decimal(str(val))

        sal_dec = Decimal("0.00")
        for s in (salary_payments or []):
            val = _get(s, "amount", 0.0)
            if val is not None:
                sal_dec += Decimal(str(val))

        cent = Decimal("0.01")
        cash_sales_dec = cash_sales_dec.quantize(cent, ROUND_HALF_UP)
        true_net = (net_sales_dec - exp_dec - sal_dec).quantize(cent, ROUND_HALF_UP)
        profit_accrual = true_net
        profit_cash = (cash_sales_dec - exp_dec - sal_dec).quantize(cent, ROUND_HALF_UP)
        outstanding = (rev_dec - paid_dec).quantize(cent, ROUND_HALF_UP)

        return FinancialSummary(
            total_invoiced_revenue=rev_dec.quantize(Decimal("0.01"), ROUND_HALF_UP),
            total_collected_payments=paid_dec.quantize(Decimal("0.01"), ROUND_HALF_UP),
            total_expenses=exp_dec.quantize(Decimal("0.01"), ROUND_HALF_UP),
            total_salaries_paid=sal_dec.quantize(Decimal("0.01"), ROUND_HALF_UP),
            total_outstanding_receivables=outstanding,
            total_tax_collected=tax_dec.quantize(Decimal("0.01"), ROUND_HALF_UP),
            net_profit_accrual=profit_accrual,
            net_profit_cash_basis=profit_cash,
            net_profit=true_net,
            net_sales_revenue=net_sales_dec.quantize(cent, ROUND_HALF_UP),
            cash_sales_revenue=cash_sales_dec,
            unallocated_customer_deposits=unallocated_dec.quantize(cent, ROUND_HALF_UP),
        )

    @staticmethod
    def calculate_customer_balance(invoices, payments) -> Decimal:
        """Return a customer's outstanding balance using invoice totals minus payments.

        Cancelled invoices are excluded. Decimal arithmetic is used so customer
        statements do not lose cents through binary floating-point operations.
        """
        def _get(obj, key, default=0.0):
            if isinstance(obj, dict):
                return obj.get(key, default)
            return getattr(obj, key, default)

        invoiced = Decimal("0.00")
        for invoice in (invoices or []):
            status = str(_get(invoice, "status", ""))
            if status in (InvoiceStatus.CANCELLED.value, "CANCELLED"):
                continue
            value = _get(invoice, "total_amount", _get(invoice, "total", 0.0))
            if value is not None:
                invoiced += Decimal(str(value))

        paid = Decimal("0.00")
        for payment in (payments or []):
            value = _get(payment, "amount", 0.0)
            if value is not None:
                paid += Decimal(str(value))

        balance = (invoiced - paid).quantize(Decimal("0.01"), ROUND_HALF_UP)
        return balance

    @classmethod
    def compute_financial_summary(cls, invoices, payments, expenses, salary_payments=None) -> FinancialSummary:
        """Alias for calculate_summary."""
        return cls.calculate_summary(invoices, payments, expenses, salary_payments)
