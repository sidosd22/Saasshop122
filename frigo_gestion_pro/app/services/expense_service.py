"""
Operational Expenses and Outflow Service
"""
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.business.sequence import SequenceGenerator
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.expense import Expense, ExpenseCategory
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.settings_repository import SettingsRepository
from frigo_gestion_pro.app.repositories.expense_repository import ExpenseRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_positive_number,
    validate_required_string,
)
from frigo_gestion_pro.app.utils.logger import logger


class ExpenseService:
    """Handles recording and categorization of cold warehouse running costs."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.expense_repo = ExpenseRepository()
        self.audit_repo = AuditRepository()
        self.settings_repo = SettingsRepository()

    def get_all_expenses(self) -> List[Expense]:
        with self.db.session_scope() as session:
            expenses = self.expense_repo.get_all(session)
            for e in expenses:
                session.expunge(e)
            return expenses

    def get_expense_by_id(self, expense_id: int) -> Optional[Expense]:
        with self.db.session_scope() as session:
            e = self.expense_repo.get_by_id(session, expense_id)
            if e:
                session.expunge(e)
            return e

    @require_permission(Permissions.EXPENSES_CREATE)
    def record_expense(
        self,
        category: str,
        amount: float,
        description: str,
        expense_date: Optional[date] = None,
        recipient: Optional[str] = None,
        payment_method: str = "ESPECES",
        reference_number: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Expense:
        """Records a operational disbursement / charge."""
        desc_clean = validate_required_string(description, "description", min_len=2)
        amt = Decimal(str(validate_positive_number(amount, "amount")))
        exp_dt = expense_date or date.today()

        with self.db.session_scope() as session:
            exp_number = SequenceGenerator.generate_expense_number(session)
            expense = Expense(
                expense_number=exp_number,
                category=category.upper(),
                amount=amt,
                expense_date=exp_dt,
                description=desc_clean,
                recipient=recipient.strip() if recipient else None,
                payment_method=payment_method.upper(),
                invoice_reference=reference_number.strip() if reference_number else None,
                created_by_user_id=None,
            )
            self.expense_repo.add(session, expense)

            currency_code = self.settings_repo.get_value(session, "currency_code", "DZD") or "DZD"
            audit = AuditLog(
                username=operator_username,
                action="RECORD_EXPENSE",
                entity="EXPENSE",
                entity_id=expense.expense_number,
                details=f"Expense #{expense.expense_number} ({amt} {currency_code} - {category}): {description}",
            )
            self.audit_repo.add(session, audit)
            session.expunge(expense)
            logger.info(f"Expense '{expense.expense_number}' recorded.")
            return expense

    @require_permission(Permissions.EXPENSES_DELETE)
    def delete_expense(self, expense_id: int, operator_username: str = "SYSTEM") -> bool:
        with self.db.session_scope() as session:
            expense = self.expense_repo.get_by_id(session, expense_id)
            if not expense:
                return False

            self.expense_repo.delete(session, expense)
            audit = AuditLog(
                username=operator_username,
                action="DELETE_EXPENSE",
                entity="EXPENSE",
                entity_id=str(expense_id),
                details=f"Expense ID {expense_id} deleted.",
            )
            self.audit_repo.add(session, audit)
            return True
