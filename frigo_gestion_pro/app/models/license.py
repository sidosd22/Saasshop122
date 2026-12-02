"""
License Record Model
"""
import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    DateTime,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column
from frigo_gestion_pro.app.database.base import Base


class LicenseStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    INVALID = "INVALID"
    UNACTIVATED = "UNACTIVATED"


class LicenseRecord(Base):
    __tablename__ = "licenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    license_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    customer_name: Mapped[str] = mapped_column(String(150), nullable=False)
    company_name: Mapped[str] = mapped_column(String(150), nullable=False)
    edition: Mapped[str] = mapped_column(String(50), nullable=False, default="COMMERCIAL")
    machine_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    features: Mapped[str] = mapped_column(Text, nullable=False, default="*")  # JSON or comma-separated
    max_chambers: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    signature: Mapped[str] = mapped_column(Text, nullable=False)
    raw_payload: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=LicenseStatus.UNACTIVATED.value)
    activated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
