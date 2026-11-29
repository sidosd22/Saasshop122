"""
Financial Accounting Transaction Model
"""
import enum
from decimal import Decimal
from datetime import date, datetime
from typing import Optional
from sqlalchemy import (
    CheckConstraint,
    Date,
    Numeric,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin


class TransactionType(str, enum.Enum):
    REVENUE = "REVENUE"        # Facturation / Prestation de stockage
    PAYMENT = "PAYMENT"        # Encaissement Client (Règlement)
    EXPENSE = "EXPENSE"        # Dépense / Charge d'exploitation
    ADJUSTMENT = "ADJUSTMENT"  # Ajustement comptable / Avoir


class Transaction(Base, TimestampMixin):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    transaction_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    # Optional references
    customer_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    invoice_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True, index=True)
    payment_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("payments.id", ondelete="SET NULL"), nullable=True, index=True)
    expense_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("expenses.id", ondelete="SET NULL"), nullable=True, index=True)

    description: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    @property
    def reference_number(self) -> str:
        return self.transaction_number

    @property
    def debit(self) -> float:
        """Returns debit amount in accounting notation."""
        if self.transaction_type in [TransactionType.EXPENSE.value, "EXPENSE"]:
            return self.amount
        return 0.0

    @property
    def credit(self) -> float:
        """Returns credit amount in accounting notation."""
        if self.transaction_type in [TransactionType.REVENUE.value, TransactionType.PAYMENT.value, "REVENUE", "PAYMENT"]:
            return self.amount
        return 0.0

    __table_args__ = (
        CheckConstraint("amount >= 0", name="check_transaction_amount_non_negative"),
    )
