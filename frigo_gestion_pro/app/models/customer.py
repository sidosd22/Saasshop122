"""
Customer Model
"""
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import CheckConstraint, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin


class Customer(Base, TimestampMixin):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    company: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, index=True)
    tax_identifier: Mapped[Optional[str]] = mapped_column(String(60), nullable=True, index=True)  # NIF / NIS / RC / AI
    email: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    @property
    def wilaya(self) -> Optional[str]:
        return self.address

    @wilaya.setter
    def wilaya(self, val: Optional[str]):
        if val and not self.address:
            self.address = val

    @property
    def nif(self) -> Optional[str]:
        return self.tax_identifier

    @nif.setter
    def nif(self, val: Optional[str]):
        if val and not self.tax_identifier:
            self.tax_identifier = val

    # Relationships
    storage_batches: Mapped[List["StorageBatch"]] = relationship("StorageBatch", back_populates="customer", lazy="selectin")
    shipments: Mapped[List["Shipment"]] = relationship("Shipment", back_populates="customer", lazy="selectin")
    payments: Mapped[List["Payment"]] = relationship("Payment", back_populates="customer", lazy="selectin")
    invoices: Mapped[List["Invoice"]] = relationship("Invoice", back_populates="customer", lazy="selectin")

    @property
    def current_balance(self):
        from decimal import Decimal
        try:
            if self.invoices:
                bal = sum(
                    Decimal(str(inv.remaining_balance)).quantize(Decimal("0.01"))
                    for inv in self.invoices
                    if inv.status in ["UNPAID", "ISSUED", "PARTIALLY_PAID"]
                )
                return Decimal(str(bal)).quantize(Decimal("0.01"))
        except Exception:
            pass
        return Decimal("0.00")

    @property
    def balance(self) -> Decimal:
        """Exact monetary balance; presentation layers may convert for widgets."""
        return self.current_balance

    __table_args__ = (
        CheckConstraint("length(name) >= 2", name="check_customer_name_length"),
    )

