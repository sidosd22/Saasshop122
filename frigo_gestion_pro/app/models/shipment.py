"""
Shipment (Bons d'Entrée et Bons de Sortie) Models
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


class ShipmentType(str, enum.Enum):
    ENTRY = "ENTRY"   # Bon d'Entrée
    EXIT = "EXIT"     # Bon de Sortie


class Shipment(Base, TimestampMixin):
    __tablename__ = "shipments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shipment_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    shipment_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # ENTRY or EXIT
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)

    shipment_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    driver_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    vehicle_plate: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Totals
    total_quantity: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    total_weight_kg: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    total_box_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_pallet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Exit Specific calculations
    freinte_kg: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    net_weight_kg: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    calculated_fee: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="SYSTEM")
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="shipments")
    items: Mapped[List["ShipmentItem"]] = relationship("ShipmentItem", back_populates="shipment", cascade="all, delete-orphan")


    __table_args__ = (
        CheckConstraint("total_weight_kg >= 0", name="check_shipment_weight_non_negative"),
        CheckConstraint("total_box_count >= 0", name="check_shipment_boxes_non_negative"),
        CheckConstraint("total_pallet_count >= 0", name="check_shipment_pallets_non_negative"),
        CheckConstraint("freinte_kg >= 0", name="check_shipment_freinte_non_negative"),
        CheckConstraint("net_weight_kg >= 0", name="check_shipment_net_weight_non_negative"),
        CheckConstraint("calculated_fee >= 0", name="check_shipment_fee_non_negative"),
    )


class ShipmentItem(Base, TimestampMixin):
    __tablename__ = "shipment_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shipment_id: Mapped[int] = mapped_column(Integer, ForeignKey("shipments.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("storage_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    chamber_id: Mapped[int] = mapped_column(Integer, ForeignKey("chambers.id", ondelete="RESTRICT"), nullable=False, index=True)

    quantity: Mapped[Decimal] = mapped_column(Numeric(15, 3), nullable=False, default=Decimal("0.000"))
    pallet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(15, 3), nullable=False)
    box_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Unit price & freinte at time of exit/entry
    unit_price: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    pricing_unit: Mapped[str] = mapped_column(String(30), nullable=False, default="PER_KG_DAY")
    freinte_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    freinte_weight_kg: Mapped[Decimal] = mapped_column(Numeric(15, 3), nullable=False, default=Decimal("0.000"))
    net_weight_kg: Mapped[Decimal] = mapped_column(Numeric(15, 3), nullable=False, default=Decimal("0.000"))
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    line_total: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))

    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    @property
    def gross_weight_kg(self) -> Decimal:
        return self.weight_kg

    # Relationships
    shipment: Mapped[Shipment] = relationship("Shipment", back_populates="items")
    batch: Mapped[Optional["StorageBatch"]] = relationship("StorageBatch", back_populates="shipment_items")
    product: Mapped["Product"] = relationship("Product")
    chamber: Mapped["Chamber"] = relationship("Chamber")

    __table_args__ = (
        CheckConstraint("weight_kg > 0", name="check_shipment_item_weight_positive"),
        CheckConstraint("box_count >= 0", name="check_shipment_item_boxes_non_negative"),
        CheckConstraint("pallet_count >= 0", name="check_shipment_item_pallets_non_negative"),
    )
