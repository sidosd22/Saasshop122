"""
Chamber (Chambre Froide) Model
"""
import enum
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import CheckConstraint, Float, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin


class ChamberStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"        # Disponible (0% to under capacity)
    PARTIAL = "PARTIAL"            # Partiellement occupée
    FULL = "FULL"                  # Complète / Saturée
    MAINTENANCE = "MAINTENANCE"    # En maintenance / arrêt technique


class Chamber(Base, TimestampMixin):
    __tablename__ = "chambers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    location: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    capacity_kg: Mapped[float] = mapped_column(Float, nullable=False, default=10000.0)
    capacity_boxes: Mapped[int] = mapped_column(Integer, nullable=False, default=500)
    temperature_min: Mapped[float] = mapped_column(Float, nullable=False, default=-2.0)
    temperature_max: Mapped[float] = mapped_column(Float, nullable=False, default=4.0)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=ChamberStatus.AVAILABLE.value)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Property Aliases for backward/forward compatibility
    @property
    def max_weight_capacity_kg(self) -> float:
        return self.capacity_kg

    @max_weight_capacity_kg.setter
    def max_weight_capacity_kg(self, value: float):
        self.capacity_kg = value

    @property
    def max_box_capacity(self) -> int:
        return self.capacity_boxes

    @max_box_capacity.setter
    def max_box_capacity(self, value: int):
        self.capacity_boxes = value

    @property
    def current_occupancy_tonnes(self):
        total_kg = Decimal("0")
        try:
            if self.storage_batches:
                total_kg = sum(
                    (Decimal(str(b.remaining_weight_kg or 0)) for b in self.storage_batches
                     if b.status in ("ACTIVE", "STORED", "PARTIALLY_EXITED", "PARTIALLY_RELEASED")),
                    Decimal("0"),
                )
        except Exception:
            pass
        return (total_kg / Decimal("1000")).quantize(Decimal("0.001"))

    # Relationships
    storage_batches: Mapped[List["StorageBatch"]] = relationship("StorageBatch", back_populates="chamber", lazy="selectin")
    temperature_logs: Mapped[List["TemperatureLog"]] = relationship(
        "TemperatureLog",
        back_populates="chamber",
        order_by="desc(TemperatureLog.timestamp)",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint("capacity_kg > 0", name="check_chamber_capacity_kg_positive"),
        CheckConstraint("capacity_boxes >= 0", name="check_chamber_capacity_boxes_non_negative"),
        CheckConstraint("temperature_min <= temperature_max", name="check_chamber_temp_range"),
    )
