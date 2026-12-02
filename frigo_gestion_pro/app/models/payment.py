"""
Payment Model
"""
import enum
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin


class PaymentMethod(str, enum.Enum):
    CASH = "CASH"                    # Espèces
    CHECK = "CHECK"                  # Chèque bancaire
    BANK = "BANK"                    # Chèque bancaire
    CCP = "CCP"                      # Chèque / Virement CCP Algérie Poste
    TRANSFER = "TRANSFER"            # Virement Bancaire
    BANK_TRANSFER = "BANK_TRANSFER"  # Virement Bancaire
    OTHER = "OTHER"                  # Autre


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payment_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    invoice_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True, index=True)

    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(30), nullable=False, default=PaymentMethod.CASH.value)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    reference: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # Check number, CCP slip number, etc.
    bank_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    check_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="SYSTEM")
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    @property
    def reference_number(self) -> Optional[str]:
        return self.reference or self.check_number

    @reference_number.setter
    def reference_number(self, val: Optional[str]):
        self.reference = val


    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="payments")
    invoice: Mapped[Optional["Invoice"]] = relationship("Invoice", back_populates="payments")

    __table_args__ = (
        CheckConstraint("amount > 0", name="check_payment_amount_positive"),
    )
