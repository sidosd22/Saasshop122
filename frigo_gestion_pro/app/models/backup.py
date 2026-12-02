"""
Backup Record Model
"""
import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, utcnow_naive


class BackupType(str, enum.Enum):
    MANUAL = "MANUAL"
    AUTOMATIC = "AUTOMATIC"
    PRE_RESTORE = "PRE_RESTORE"


class BackupStatus(str, enum.Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    RESTORED = "RESTORED"


class BackupRecord(Base):
    __tablename__ = "backup_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    filepath: Mapped[str] = mapped_column(String(500), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)

    @property
    def file_path(self) -> str:
        return self.filepath

    @property
    def file_size_bytes(self) -> int:
        return self.size_bytes

    @property
    def created_by(self) -> str:
        """Display name kept compatible with legacy UI code."""
        return self.user.username if self.user is not None else "SYSTEM"

    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    backup_type: Mapped[str] = mapped_column(String(30), nullable=False, default=BackupType.MANUAL.value)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=BackupStatus.SUCCESS.value)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False, index=True)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped[Optional["User"]] = relationship("User")
