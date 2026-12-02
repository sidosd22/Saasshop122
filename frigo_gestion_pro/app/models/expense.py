"""
Expense (Dépenses / Charges) Model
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


class ExpenseCategory(str, enum.Enum):
    ELECTRICITY = "ELECTRICITY"          # Électricité Sonelgaz
    MAINTENANCE = "MAINTENANCE"          # Entretien & Réparation Frigorifique
    REFRIGERANT_GAS = "REFRIGERANT_GAS"  # Gaz Frigorigène (R404A, R507, etc.)
    SALARIES = "SALARIES"                # Salaires & Main d'œuvre
    RENT = "RENT"                        # Loyer / Bail
    FUEL = "FUEL"                        # Carburant / Groupe Électrogène
    PACKAGING = "PACKAGING"              # Palettes & Emballages
    TAXES = "TAXES"                      # Impôts & Taxes
    WATER = "WATER"                      # Eau
    OTHER = "OTHER"                      # Divers / Autre


class Expense(Base, TimestampMixin):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    expense_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, default=ExpenseCategory.ELECTRICITY.value, index=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    payment_method: Mapped[str] = mapped_column(String(30), nullable=False, default="CASH")
    recipient: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # Bénéficiaire / Fournisseur
    invoice_reference: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # N° Facture Fournisseur
    reference: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # Facture Sonelgaz, Reçu, etc.
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    __table_args__ = (
        CheckConstraint("amount > 0", name="check_expense_amount_positive"),
        CheckConstraint("length(description) >= 2", name="check_expense_description_length"),
    )
