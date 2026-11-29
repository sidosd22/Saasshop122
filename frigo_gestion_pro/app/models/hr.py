"""
HR and Payroll Models for Frigo Gestion Pro
Tracks worker salaries, salary payments (regular and advances), and cumulative worker debt.
"""
from decimal import Decimal
from datetime import date
from enum import Enum
from typing import Optional
from sqlalchemy import Boolean, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin


class PaymentFrequency(str, Enum):
    DAILY = "JOURNALIER"
    WEEKLY = "HEBDOMADAIRE"
    MONTHLY = "MENSUEL"


class WorkerSalary(Base, TimestampMixin):
    """Configuration for worker base pay and frequency."""
    __tablename__ = "worker_salaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    base_salary: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=Decimal('0.00'), nullable=False)
    payment_frequency: Mapped[str] = mapped_column(
        String(30),
        default=PaymentFrequency.MONTHLY.value,
        nullable=False
    )
    daily_rate: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=Decimal('0.00'), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    employee: Mapped["Employee"] = relationship("Employee", backref="salary_config")

    def to_dict(self):
        return {
            "id": self.id,
            "employee_id": self.employee_id,
            "base_salary": self.base_salary,
            "payment_frequency": self.payment_frequency,
            "daily_rate": self.daily_rate,
            "is_active": self.is_active,
            "notes": self.notes or "",
        }


class SalaryPayment(Base, TimestampMixin):
    """Records every DZD disbursement to an employee/worker."""
    __tablename__ = "salary_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payment_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    payment_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    payment_method: Mapped[str] = mapped_column(String(40), default="ESPECES", nullable=False)
    is_advance: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # Avance sur salaire
    period_label: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)   # e.g., "08/2026"
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    employee: Mapped["Employee"] = relationship("Employee", backref="salary_payments")
    creator: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by])

    def to_dict(self):
        return {
            "id": self.id,
            "payment_number": self.payment_number,
            "employee_id": self.employee_id,
            "employee_name": self.employee.full_name if self.employee else "",
            "amount": self.amount,
            "payment_date": str(self.payment_date),
            "payment_method": self.payment_method,
            "is_advance": self.is_advance,
            "period_label": self.period_label or "",
            "notes": self.notes or "",
        }


class WorkerDebt(Base, TimestampMixin):
    """Tracks cumulative advances / debt for each employee."""
    __tablename__ = "worker_debts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    total_advances: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=Decimal('0.00'), nullable=False)
    total_deducted: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=Decimal('0.00'), nullable=False)
    current_debt: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=Decimal('0.00'), nullable=False)
    last_updated: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)

    employee: Mapped["Employee"] = relationship("Employee", backref="debt_record")

    def to_dict(self):
        return {
            "id": self.id,
            "employee_id": self.employee_id,
            "employee_name": self.employee.full_name if self.employee else "",
            "total_advances": self.total_advances,
            "total_deducted": self.total_deducted,
            "current_debt": self.current_debt,
            "last_updated": str(self.last_updated),
        }
