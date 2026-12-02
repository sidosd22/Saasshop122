"""
Product Model
"""
import enum
from typing import List, Optional
from decimal import Decimal
from sqlalchemy import Boolean, CheckConstraint, Float, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin
from frigo_gestion_pro.app.models.storage import PricingUnit


class ProductUnit(str, enum.Enum):
    KG = "KG"
    BOX = "BOX"
    PALLET = "PALLET"
    TONNE = "TONNE"
    BAG = "BAG"


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="GÉNÉRAL", index=True)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default=ProductUnit.KG.value)
    default_storage_price: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))  # DA per unit/period
    default_unit_price: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    default_pricing_unit: Mapped[str] = mapped_column(String(30), nullable=False, default=PricingUnit.PER_KG_DAY.value)
    default_freinte_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("2.00"))
    ideal_temp_c: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    humidity_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=85.0)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    storage_batches: Mapped[List["StorageBatch"]] = relationship("StorageBatch", back_populates="product")


    __table_args__ = (
        CheckConstraint("length(name) >= 2", name="check_product_name_min_length"),
        CheckConstraint("default_storage_price >= 0", name="check_product_default_price_non_negative"),
    )
