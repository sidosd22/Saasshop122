"""
Invoice and InvoiceItem Models
"""
import enum
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin


class InvoiceStatus(str, enum.Enum):
    DRAFT = "DRAFT"                      # Brouillon
    ISSUED = "UNPAID"                    # Émise / Non payée
    UNPAID = "UNPAID"                    # Émise / Non payée
    PARTIALLY_PAID = "PARTIALLY_PAID"    # Partiellement payée
    PAID = "PAID"                        # Totalement réglée
    CANCELLED = "CANCELLED"              # Annulée


class Invoice(Base, TimestampMixin):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    # One exit shipment may create at most one invoice. NULL for manual invoices.
    source_shipment_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("shipments.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
        index=True,
    )

    issue_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Financial components
    subtotal: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))  # Tax rate is injected from the active country profile
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    remaining_balance: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))

    status: Mapped[str] = mapped_column(String(30), nullable=False, default=InvoiceStatus.UNPAID.value, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="SYSTEM")
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


    # Compatibility aliases
    @property
    def invoice_date(self) -> date:
        return self.issue_date

    @property
    def payment_due_date(self) -> Optional[date]:
        return self.due_date

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="invoices")
    items: Mapped[List["InvoiceItem"]] = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    payments: Mapped[List["Payment"]] = relationship("Payment", back_populates="invoice")

    __table_args__ = (
        CheckConstraint("subtotal >= 0", name="check_invoice_subtotal_non_negative"),
        CheckConstraint("discount_amount >= 0", name="check_invoice_discount_non_negative"),
        CheckConstraint("tax_rate >= 0", name="check_invoice_tax_rate_non_negative"),
        CheckConstraint("tax_amount >= 0", name="check_invoice_tax_amount_non_negative"),
        CheckConstraint("total_amount >= 0", name="check_invoice_total_non_negative"),
        CheckConstraint("paid_amount >= 0", name="check_invoice_paid_non_negative"),
        CheckConstraint("remaining_balance >= 0", name="check_invoice_balance_non_negative"),
    )


class InvoiceItem(Base, TimestampMixin):
    __tablename__ = "invoice_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_id: Mapped[int] = mapped_column(Integer, ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("storage_batches.id", ondelete="SET NULL"), nullable=True, index=True)

    description: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(15, 3), nullable=False, default=Decimal('1.000'))
    unit: Mapped[str] = mapped_column(String(30), nullable=False, default="KG")
    unit_price: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal('0.00'))
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    total_price: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal('0.00'))

    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    @property
    def subtotal(self) -> float:
        return self.total_price

    # Relationships
    invoice: Mapped[Invoice] = relationship("Invoice", back_populates="items")
    batch: Mapped[Optional["StorageBatch"]] = relationship("StorageBatch", back_populates="invoice_items")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="check_invoice_item_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="check_invoice_item_price_non_negative"),
        CheckConstraint("duration_days >= 0", name="check_invoice_item_duration_non_negative"),
        CheckConstraint("total_price >= 0", name="check_invoice_item_total_non_negative"),
    )
