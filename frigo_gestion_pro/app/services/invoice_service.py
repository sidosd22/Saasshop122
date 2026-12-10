"""
Commercial Invoicing and Billing Service
"""
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from frigo_gestion_pro.app.business.sequence import SequenceGenerator
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.models.invoice import Invoice, InvoiceItem, InvoiceStatus
from frigo_gestion_pro.app.models.shipment import Shipment
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.customer_repository import CustomerRepository
from frigo_gestion_pro.app.repositories.invoice_repository import InvoiceRepository
from frigo_gestion_pro.app.repositories.settings_repository import SettingsRepository
from frigo_gestion_pro.app.repositories.shipment_repository import ShipmentRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_positive_number,
    validate_percentage,
)
from frigo_gestion_pro.app.utils.logger import logger
from frigo_gestion_pro.app.utils.text import strip_bidi_controls


class InvoiceService:
    """Handles invoice drafting, tax calculation, PDF linkage, and customer ledger debits."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.invoice_repo = InvoiceRepository()
        self.customer_repo = CustomerRepository()
        self.shipment_repo = ShipmentRepository()
        self.settings_repo = SettingsRepository()
        self.audit_repo = AuditRepository()

    def get_all_invoices(self) -> List[Invoice]:
        with self.db.session_scope() as session:
            invoices = self.invoice_repo.get_all(session)
            for inv in invoices:
                _ = inv.customer.name
                _ = len(inv.items)
                session.expunge(inv)
            return invoices

    def get_invoice_by_id(self, invoice_id: int) -> Optional[Invoice]:
        with self.db.session_scope() as session:
            inv = self.invoice_repo.get_by_id(session, invoice_id)
            if inv:
                _ = inv.customer.name
                _ = [it.description for it in inv.items]
                _ = [p.amount for p in inv.payments]
                session.expunge(inv)
            return inv

    def get_invoice_by_number(self, invoice_number: str) -> Optional[Invoice]:
        with self.db.session_scope() as session:
            inv = self.invoice_repo.get_by_number(session, invoice_number)
            if inv:
                _ = inv.customer.name
                _ = [it.description for it in inv.items]
                _ = [p.amount for p in inv.payments]
                session.expunge(inv)
            return inv

    @require_permission(Permissions.INVOICES_CREATE)
    def create_invoice(
        self,
        customer_id: int,
        items_data: List[Dict[str, Any]],
        issue_date: Optional[date] = None,
        due_date: Optional[date] = None,
        tax_rate: Optional[float] = None,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
        source_shipment_id: Optional[int] = None,
    ) -> Invoice:
        """
        Creates and issues a new commercial invoice.
        """
        if not items_data:
            raise ValidationError("items", "Invoice requires at least one line item.")

        inv_date = issue_date or date.today()

        with self.db.session_scope() as session:
            if source_shipment_id is not None:
                existing_invoice = session.execute(
                    select(Invoice).where(Invoice.source_shipment_id == source_shipment_id)
                ).scalar_one_or_none()
                if existing_invoice:
                    _ = existing_invoice.customer.name
                    _ = [item.description for item in existing_invoice.items]
                    session.expunge(existing_invoice)
                    return existing_invoice

            customer = self.customer_repo.get_by_id(session, customer_id)
            if not customer:
                raise ValidationError("customer", "Customer not found.")

            if tax_rate is None:
                stored_tax = self.settings_repo.get_value(session, "default_tax_rate", None)
                if stored_tax is None:
                    from frigo_gestion_pro.app.config.countries import CountryRegistry
                    country_code = self.settings_repo.get_value(session, "country_code", "DZ") or "DZ"
                    cfg = CountryRegistry.get_country(country_code, CountryRegistry.get_default_country())
                    stored_tax = str(cfg.suggested_tax_rate if cfg else 0)
                effective_tax_rate = Decimal(str(validate_percentage(stored_tax or "0", "tax_rate")))
            else:
                effective_tax_rate = Decimal(str(validate_percentage(tax_rate, "tax_rate")))

            prefix_fmt = self.settings_repo.get_value(session, "invoice_prefix_format", "FACT-{COUNTRY}-{YEAR}-")
            country_code = self.settings_repo.get_value(session, "country_code", "DZ") or "DZ"
            prefix_fmt = prefix_fmt.replace("{COUNTRY}", country_code.upper())
            inv_number = SequenceGenerator.generate_invoice_number(session, prefix_template=prefix_fmt)

            invoice = Invoice(
                invoice_number=inv_number,
                customer_id=customer.id,
                source_shipment_id=source_shipment_id,
                issue_date=inv_date,
                due_date=due_date,
                tax_rate=effective_tax_rate,
                status=InvoiceStatus.ISSUED.value,
                notes=notes.strip() if notes else None,
                created_by=operator_username,
            )

            cent = Decimal("0.01")
            subtotal = Decimal("0.00")

            for idx, it in enumerate(items_data):
                desc = strip_bidi_controls(str(it.get("description", f"Prestation Frigorifique {idx+1}"))).strip()
                desc = desc or f"Prestation Frigorifique {idx+1}"
                qty = Decimal(str(validate_positive_number(it.get("quantity", 1), f"items[{idx}].quantity")))
                u_price = Decimal(str(validate_positive_number(it.get("unit_price", 0), f"items[{idx}].unit_price", allow_zero=True)))
                line_total = (qty * u_price).quantize(cent, rounding=ROUND_HALF_UP)

                item_obj = InvoiceItem(
                    description=desc,
                    quantity=qty,
                    unit_price=u_price,
                    total_price=line_total,
                )
                invoice.items.append(item_obj)
                subtotal += line_total

            subtotal = subtotal.quantize(cent, rounding=ROUND_HALF_UP)
            tax_amount = (subtotal * (effective_tax_rate / Decimal("100.0"))).quantize(cent, rounding=ROUND_HALF_UP)
            total_amount = (subtotal + tax_amount).quantize(cent, rounding=ROUND_HALF_UP)

            invoice.subtotal = subtotal
            invoice.tax_amount = tax_amount
            invoice.total_amount = total_amount
            invoice.paid_amount = Decimal("0.0")
            invoice.remaining_balance = total_amount

            self.invoice_repo.add(session, invoice)

            currency_code = self.settings_repo.get_value(session, "currency_code", "DZD") or "DZD"
            audit = AuditLog(
                username=operator_username,
                action="CREATE_INVOICE",
                entity="INVOICE",
                entity_id=invoice.invoice_number,
                details=f"Invoice #{invoice.invoice_number} ({total_amount} {currency_code} TTC) issued to {customer.name}",
            )
            self.audit_repo.add(session, audit)

            _ = invoice.customer.name
            _ = [it.description for it in invoice.items]
            session.expunge(invoice)
            logger.info(f"Invoice '{invoice.invoice_number}' created.")
            return invoice

    @require_permission(Permissions.INVOICES_CREATE)
    def create_invoice_from_exit_shipment(
        self, shipment_id: int, operator_username: str = "SYSTEM"
    ) -> Invoice:
        """
        Converts a Bon de Sortie into an official commercial invoice.
        """
        with self.db.session_scope() as session:
            shipment = self.shipment_repo.get_by_id(session, shipment_id)
            if not shipment:
                raise ValidationError("shipment", "Shipment not found.")

            existing_invoice = session.execute(
                select(Invoice).where(Invoice.source_shipment_id == shipment.id)
            ).scalar_one_or_none()
            if existing_invoice:
                _ = existing_invoice.customer.name
                _ = [item.description for item in existing_invoice.items]
                session.expunge(existing_invoice)
                return existing_invoice

            items = []
            for item in shipment.items:
                p_name = item.product.name if item.product else "Marchandise Frigo"
                desc = (
                    f"Stockage {p_name} - {item.net_weight_kg:,.2f} kg net "
                    f"({item.duration_days} jours @ {item.unit_price} {self.settings_repo.get_value(session, 'currency_code', 'DZD') or 'DZD'})"
                )
                items.append({
                    "description": desc,
                    "quantity": 1,
                    "unit_price": Decimal(str(item.line_total)),
                })

            invoice = self.create_invoice(
                customer_id=shipment.customer_id,
                items_data=items,
                notes=f"Générée à partir du Bon de Sortie #{shipment.shipment_number}",
                operator_username=operator_username,
                source_shipment_id=shipment.id,
            )
            return invoice

    @require_permission(Permissions.INVOICES_CANCEL)
    def cancel_invoice(self, invoice_id: int, operator_username: str = "SYSTEM") -> bool:
        """Cancels an invoice if no payments are recorded."""
        with self.db.session_scope() as session:
            invoice = self.invoice_repo.get_by_id(session, invoice_id)
            if not invoice:
                return False

            if len(invoice.payments) > 0:
                raise ValidationError("invoice", "Cannot cancel an invoice with recorded payments.")

            invoice.status = InvoiceStatus.CANCELLED.value
            invoice.remaining_balance = Decimal("0.0")
            # The exit shipment → invoice link is unique. A cancelled invoice
            # must release it, otherwise the shipment could never be invoiced
            # again and the idempotency lookup would hand back the cancelled
            # document as if it were a valid bill.
            released_shipment = invoice.source_shipment_id
            invoice.source_shipment_id = None

            audit = AuditLog(
                username=operator_username,
                action="CANCEL_INVOICE",
                entity="INVOICE",
                entity_id=invoice.invoice_number,
                details=(
                    f"Invoice #{invoice.invoice_number} was cancelled."
                    + (f" Shipment #{released_shipment} can be invoiced again." if released_shipment else "")
                ),
            )
            self.audit_repo.add(session, audit)
            return True
