"""
Temperature Log Model
"""
import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, utcnow_naive


class TemperatureSource(str, enum.Enum):
    MANUAL = "MANUAL"      # Saisie manuelle par l'opérateur
    SENSOR = "SENSOR"      # Sonde connectée / IoT (future extension)


class TemperatureLog(Base):
    __tablename__ = "temperature_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chamber_id: Mapped[int] = mapped_column(Integer, ForeignKey("chambers.id", ondelete="CASCADE"), nullable=False, index=True)
    temperature: Mapped[float] = mapped_column(Float, nullable=False)
    humidity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_alert: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False, index=True)
    recorded_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    source: Mapped[str] = mapped_column(String(30), nullable=False, default=TemperatureSource.MANUAL.value)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationship
    chamber: Mapped["Chamber"] = relationship("Chamber", back_populates="temperature_logs")
