"""
Customer Management Service
"""
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.business.accounting_engine import AccountingEngine
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.customer_repository import CustomerRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_phone,
    validate_required_string,
)
from frigo_gestion_pro.app.utils.logger import logger


class CustomerService:
    """Handles customer CRUD, account balances, and contact directories."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.customer_repo = CustomerRepository()
        self.audit_repo = AuditRepository()

    def get_all_customers(self) -> List[Customer]:
        with self.db.session_scope() as session:
            customers = self.customer_repo.get_all_ordered(session)
            for c in customers:
                session.expunge(c)
            return customers

    def get_customer_by_id(self, customer_id: int) -> Optional[Customer]:
        with self.db.session_scope() as session:
            customer = self.customer_repo.get_by_id(session, customer_id)
            if customer:
                session.expunge(customer)
            return customer

    def search_customers(self, query: str) -> List[Customer]:
        with self.db.session_scope() as session:
            customers = self.customer_repo.search(session, query)
            for c in customers:
                session.expunge(c)
            return customers

    @require_permission(Permissions.CUSTOMERS_CREATE)
    def create_customer(
        self,
        name: str,
        phone: Optional[str] = None,
        company: Optional[str] = None,
        tax_identifier: Optional[str] = None,
        address: Optional[str] = None,
        email: Optional[str] = None,
        notes: Optional[str] = None,
        wilaya: Optional[str] = None,
        nif: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Customer:
        """Registers a new commercial client."""
        name_clean = validate_required_string(name, "name", min_len=2)
        phone_clean = validate_phone(phone)
        effective_address = address or wilaya
        effective_tax = tax_identifier or nif

        with self.db.session_scope() as session:
            customer = Customer(
                name=name_clean,
                phone=phone_clean,
                company=company.strip() if company else None,
                tax_identifier=effective_tax.strip() if effective_tax else None,
                address=effective_address.strip() if effective_address else None,
                email=email.strip() if email else None,
                notes=notes.strip() if notes else None,
            )
            self.customer_repo.add(session, customer)


            audit = AuditLog(
                username=operator_username,
                action="CREATE_CUSTOMER",
                entity="CUSTOMER",
                entity_id=str(customer.id),
                details=f"Customer '{customer.name}' created.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(customer)
            logger.info(f"Customer '{customer.name}' (ID: {customer.id}) created.")
            return customer

    @require_permission(Permissions.CUSTOMERS_EDIT)
    def update_customer(
        self,
        customer_id: int,
        name: str,
        phone: Optional[str] = None,
        company: Optional[str] = None,
        tax_identifier: Optional[str] = None,
        address: Optional[str] = None,
        email: Optional[str] = None,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Customer:
        """Updates an existing customer profile."""
        name_clean = validate_required_string(name, "name", min_len=2)
        phone_clean = validate_phone(phone)

        with self.db.session_scope() as session:
            customer = self.customer_repo.get_by_id(session, customer_id)
            if not customer:
                raise ValidationError("customer", f"Customer with ID {customer_id} not found.")

            customer.name = name_clean
            customer.phone = phone_clean
            customer.company = company.strip() if company else None
            customer.tax_identifier = tax_identifier.strip() if tax_identifier else None
            customer.address = address.strip() if address else None
            customer.email = email.strip() if email else None
            customer.notes = notes.strip() if notes else None

            audit = AuditLog(
                username=operator_username,
                action="UPDATE_CUSTOMER",
                entity="CUSTOMER",
                entity_id=str(customer.id),
                details=f"Customer '{customer.name}' updated.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(customer)
            return customer

    @require_permission(Permissions.CUSTOMERS_DELETE)
    def delete_customer(self, customer_id: int, operator_username: str = "SYSTEM") -> bool:
        """Deletes a customer if no active storage or financial records exist."""
        with self.db.session_scope() as session:
            customer = self.customer_repo.get_by_id(session, customer_id)
            if not customer:
                return False

            if (
                len(customer.storage_batches) > 0
                or len(customer.invoices) > 0
                or len(customer.payments) > 0
                or len(customer.shipments) > 0
            ):
                raise ValidationError(
                    "customer",
                    "Cannot delete customer with existing storage batches or financial invoices.",
                )

            self.customer_repo.delete(session, customer)
            audit = AuditLog(
                username=operator_username,
                action="DELETE_CUSTOMER",
                entity="CUSTOMER",
                entity_id=str(customer_id),
                details=f"Customer ID {customer_id} deleted.",
            )
            self.audit_repo.add(session, audit)
            return True

    def get_customer_statement(self, customer_id: int) -> Dict[str, Any]:
        """Calculates realtime receivables, total invoiced, total paid, and net balance."""
        with self.db.session_scope() as session:
            customer = self.customer_repo.get_by_id(session, customer_id)
            if not customer:
                raise ValidationError("customer", "Customer not found.")

            invoices_data = [inv.to_dict() for inv in customer.invoices]
            payments_data = [p.to_dict() for p in customer.payments]
            balance = AccountingEngine.calculate_customer_balance(invoices_data, payments_data)

            return {
                "customer": customer.to_dict(),
                "balance": balance,
                "invoices_count": len(customer.invoices),
                "payments_count": len(customer.payments),
                "active_batches_count": sum(1 for b in customer.storage_batches if b.status in ("ACTIVE", "PARTIALLY_EXITED")),
            }
