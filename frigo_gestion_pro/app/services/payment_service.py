"""
Customer Payment and Cash Collection Service
"""
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.business.sequence import SequenceGenerator
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.models.invoice import Invoice, InvoiceStatus
from frigo_gestion_pro.app.models.payment import Payment, PaymentMethod
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.customer_repository import CustomerRepository
from frigo_gestion_pro.app.repositories.invoice_repository import InvoiceRepository
from frigo_gestion_pro.app.repositories.payment_repository import PaymentRepository
from frigo_gestion_pro.app.repositories.settings_repository import SettingsRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_positive_number,
)
from frigo_gestion_pro.app.utils.logger import logger


class PaymentService:
    """Handles payment recording, invoice reconciliation, and receipt generation."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.payment_repo = PaymentRepository()
        self.customer_repo = CustomerRepository()
        self.invoice_repo = InvoiceRepository()
        self.audit_repo = AuditRepository()
        self.settings_repo = SettingsRepository()

    def get_all_payments(self) -> List[Payment]:
        with self.db.session_scope() as session:
            payments = self.payment_repo.get_all(session)
            for p in payments:
                _ = p.customer.name
                _ = p.invoice.invoice_number if p.invoice else None
                session.expunge(p)
            return payments

    def get_payment_by_id(self, payment_id: int) -> Optional[Payment]:
        with self.db.session_scope() as session:
            p = self.payment_repo.get_by_id(session, payment_id)
            if p:
                _ = p.customer.name
                _ = p.invoice.invoice_number if p.invoice else None
                session.expunge(p)
            return p

    @require_permission(Permissions.PAYMENTS_CREATE)
    def record_payment(
        self,
        customer_id: int,
        amount: float,
        payment_method: str = "ESPECES",
        invoice_id: Optional[int] = None,
        payment_date: Optional[date] = None,
        reference_number: Optional[str] = None,
        bank_name: Optional[str] = None,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Payment:
        """
        Records cash or bank collection, reconciles target invoice, and generates receipt number.
        """
        pay_amt = Decimal(str(validate_positive_number(amount, "amount")))
        pay_dt = payment_date or date.today()

        with self.db.session_scope() as session:
            customer = self.customer_repo.get_by_id(session, customer_id)
            if not customer:
                raise ValidationError("customer", "Customer not found.")

            pay_number = SequenceGenerator.generate_payment_number(session)

            payment = Payment(
                payment_number=pay_number,
                customer_id=customer.id,
                invoice_id=invoice_id,
                payment_date=pay_dt,
                amount=pay_amt,
                payment_method=payment_method.upper(),
                reference_number=reference_number.strip() if reference_number else None,
                bank_name=bank_name.strip() if bank_name else None,
                notes=notes.strip() if notes else None,
                created_by=operator_username,
            )

            # Reconcile invoice if specified
            if invoice_id:
                invoice = self.invoice_repo.get_by_id(session, invoice_id)
                if not invoice:
                    raise ValidationError("invoice", "Invoice not found.")
                if invoice.customer_id != customer.id:
                    raise ValidationError("invoice", "Invoice does not belong to this customer.")
                if invoice.status == InvoiceStatus.CANCELLED.value:
                    raise ValidationError("invoice", "Cannot record a payment against a cancelled invoice.")
                remaining_before = Decimal(str(invoice.total_amount)) - Decimal(str(invoice.paid_amount))
                if pay_amt > remaining_before:
                    raise ValidationError("amount", "Payment exceeds the invoice outstanding balance.")
                invoice.paid_amount = (Decimal(str(invoice.paid_amount)) + pay_amt).quantize(Decimal("0.01"))
                invoice.remaining_balance = max(Decimal("0.00"), Decimal(str(invoice.total_amount)) - invoice.paid_amount).quantize(Decimal("0.01"))
                invoice.status = InvoiceStatus.PAID.value if invoice.remaining_balance == Decimal("0.00") else InvoiceStatus.PARTIALLY_PAID.value

            self.payment_repo.add(session, payment)

            currency_code = self.settings_repo.get_value(session, "currency_code", "DZD") or "DZD"
            audit = AuditLog(
                username=operator_username,
                action="RECORD_PAYMENT",
                entity="PAYMENT",
                entity_id=payment.payment_number,
                details=f"Payment #{payment.payment_number} ({pay_amt} {currency_code} via {payment_method}) from {customer.name}",
            )
            self.audit_repo.add(session, audit)

            _ = payment.customer.name
            _ = payment.invoice.invoice_number if payment.invoice else None
            session.expunge(payment)
            logger.info(f"Payment '{payment.payment_number}' recorded.")
            return payment
