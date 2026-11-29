"""
Storage Batch and Storage Items Models
"""
import enum
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin


class BatchStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"                        # En cours de stockage
    STORED = "STORED"                        # Alias for active / stored
    PARTIALLY_EXITED = "PARTIALLY_EXITED"    # Sortie partielle
    PARTIALLY_RELEASED = "PARTIALLY_RELEASED" # Alias
    EXITED = "EXITED"                        # Sortie totale / clôturé
    RELEASED = "RELEASED"                    # Alias for exited
    CANCELLED = "CANCELLED"                  # Annulé


class PricingUnit(str, enum.Enum):
    PER_KG_DAY = "PER_KG_DAY"          # currency / kg / day
    PER_KG_MONTH = "PER_KG_MONTH"      # currency / kg / month (30 days)
    PER_BOX_DAY = "PER_BOX_DAY"        # currency / box / day
    PER_BOX_MONTH = "PER_BOX_MONTH"    # currency / box / month
    PER_PALLET_MONTH = "PER_PALLET_MONTH" # currency / pallet / month
    FIXED = "FIXED"                    # Forfait
    FIXED_BATCH = "FIXED_BATCH"        # Forfait par lot


class StorageBatch(Base, TimestampMixin):
    __tablename__ = "storage_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    chamber_id: Mapped[int] = mapped_column(Integer, ForeignKey("chambers.id", ondelete="RESTRICT"), nullable=False, index=True)

    # Initial Storage quantities
    initial_quantity: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    initial_weight_kg: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    initial_box_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    initial_pallet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Remaining Storage quantities
    remaining_quantity: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    remaining_weight_kg: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    remaining_box_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    remaining_pallet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Dates
    entry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    expected_exit_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    actual_exit_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Pricing & Commercial rules
    unit_price: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    pricing_unit: Mapped[str] = mapped_column(String(30), nullable=False, default=PricingUnit.PER_KG_DAY.value)
    freinte_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("2.00"))  # Configurable %
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=BatchStatus.ACTIVE.value, index=True)

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="SYSTEM")
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Compatibility Helpers
    @property
    def current_weight_kg(self) -> float:
        return self.remaining_weight_kg

    @current_weight_kg.setter
    def current_weight_kg(self, value: float):
        self.remaining_weight_kg = value

    @property
    def quantity_boxes(self) -> int:
        return self.remaining_box_count

    @property
    def daily_rate_dzd(self) -> float:
        return self.unit_price

    @property
    def dailyRate(self) -> float:
        return self.unit_price

    @property
    def dailyRateDZD(self) -> float:
        """Backward-compatible alias; value uses the active system currency."""
        return self.unit_price

    @property
    def currentWeightKg(self) -> float:
        return self.remaining_weight_kg

    @property
    def initialWeightKg(self) -> float:
        return self.initial_weight_kg

    @property
    def batchNumber(self) -> str:
        return self.batch_number

    @property
    def customerName(self) -> str:
        return self.customer.name if self.customer else ""

    @property
    def customerPhone(self) -> str:
        return self.customer.phone if self.customer else ""

    @property
    def productName(self) -> str:
        return self.product.name if self.product else ""

    @property
    def chamberCode(self) -> str:
        return self.chamber.code if self.chamber else ""

    @property
    def quantityBoxes(self) -> int:
        return self.remaining_box_count

    @property
    def storageDays(self) -> int:
        from datetime import date
        end = self.actual_exit_date or date.today()
        return max(1, (end - self.entry_date).days)

    @property
    def estimatedFreinteRate(self) -> float:
        return self.freinte_percentage

    @property
    def palletCount(self) -> int:
        """Explicit pallet count; never invent a pallet from box count.

        A heuristic pallet count can silently over/under-bill storage.  Return the
        persisted operational count only; callers must provide it at entry.
        """
        return int(self.remaining_pallet_count or 0)

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="storage_batches")
    product: Mapped["Product"] = relationship("Product", back_populates="storage_batches")
    chamber: Mapped["Chamber"] = relationship("Chamber", back_populates="storage_batches")
    storage_items: Mapped[List["StorageItem"]] = relationship("StorageItem", back_populates="batch", cascade="all, delete-orphan")
    shipment_items: Mapped[List["ShipmentItem"]] = relationship("ShipmentItem", back_populates="batch")
    invoice_items: Mapped[List["InvoiceItem"]] = relationship("InvoiceItem", back_populates="batch")

    __table_args__ = (
        CheckConstraint("initial_quantity >= 0", name="check_initial_quantity_non_negative"),
        CheckConstraint("initial_weight_kg > 0", name="check_initial_weight_positive"),
        CheckConstraint("initial_box_count >= 0", name="check_initial_boxes_non_negative"),
        CheckConstraint("initial_pallet_count >= 0", name="check_initial_pallets_non_negative"),
        CheckConstraint("remaining_quantity >= 0", name="check_remaining_quantity_non_negative"),
        CheckConstraint("remaining_weight_kg >= 0", name="check_remaining_weight_non_negative"),
        CheckConstraint("remaining_box_count >= 0", name="check_remaining_boxes_non_negative"),
        CheckConstraint("remaining_pallet_count >= 0", name="check_remaining_pallets_non_negative"),
        CheckConstraint("unit_price >= 0", name="check_unit_price_non_negative"),
        CheckConstraint("freinte_percentage >= 0 AND freinte_percentage <= 100", name="check_freinte_percentage_range"),
    )


class StorageItem(Base, TimestampMixin):
    __tablename__ = "storage_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(Integer, ForeignKey("storage_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    pallet_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    box_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    location_slot: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="STORED")
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    batch: Mapped[StorageBatch] = relationship("StorageBatch", back_populates="storage_items")
