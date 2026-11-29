"""
Audit Log Model
"""
import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, utcnow_naive


class AuditAction(str, enum.Enum):
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    STORAGE_ENTRY = "STORAGE_ENTRY"
    STORAGE_EXIT = "STORAGE_EXIT"
    PAYMENT = "PAYMENT"
    INVOICE = "INVOICE"
    CANCEL = "CANCEL"
    EXPENSE = "EXPENSE"
    LICENSE_ACTIVATION = "LICENSE_ACTIVATION"
    SETTINGS_CHANGE = "SETTINGS_CHANGE"
    SETTINGS_UPDATE = "SETTINGS_UPDATE"
    BACKUP = "BACKUP"
    RESTORE = "RESTORE"


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False, default="SYSTEM")
    action: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    entity: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False, index=True)
    old_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    new_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    machine_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped[Optional["User"]] = relationship("User")

    # Compatibility alias
    @property
    def entity_type(self) -> str:
        return self.entity

    @property
    def details(self) -> Optional[str]:
        return self.new_value or self.notes

    @details.setter
    def details(self, val: Optional[str]):
        self.new_value = val
        self.notes = val
