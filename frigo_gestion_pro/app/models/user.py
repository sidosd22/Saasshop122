"""
User, Role, Permission and UserRole Models
"""
import enum
from datetime import datetime
from typing import List, Optional
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Table, Column, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from frigo_gestion_pro.app.database.base import Base, TimestampMixin


class RoleType(str, enum.Enum):
    OWNER = "OWNER"
    MANAGER = "MANAGER"
    EMPLOYEE = "EMPLOYEE"


UserRole = RoleType


# Association table for User <-> Role
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

# Association table for Role <-> Permission
role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", Integer, ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name_fr: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, default="")
    name_ar: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, default="")
    category: Mapped[str] = mapped_column(String(50), nullable=False, default="GENERAL")
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    roles: Mapped[List["Role"]] = relationship(
        "Role",
        secondary=role_permissions,
        back_populates="permissions"
    )


class Role(Base, TimestampMixin):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name_fr: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="")
    name_ar: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="")
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    users: Mapped[List["User"]] = relationship(
        "User",
        secondary=user_roles,
        back_populates="roles"
    )
    permissions: Mapped[List[Permission]] = relationship(
        "Permission",
        secondary=role_permissions,
        back_populates="roles"
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_owner: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(10), default="fr", nullable=False)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    @property
    def is_superuser(self) -> bool:
        return self.is_owner

    @is_superuser.setter
    def is_superuser(self, val: bool):
        self.is_owner = val

    roles: Mapped[List[Role]] = relationship(
        "Role",
        secondary=user_roles,
        back_populates="users",
        lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint("length(username) >= 3", name="check_username_min_length"),
        CheckConstraint("length(password_hash) >= 20", name="check_password_hash_length"),
    )

    @property
    def role(self) -> str:
        """Returns the primary role code of the user."""
        if self.is_owner:
            return RoleType.OWNER.value
        if self.roles:
            return self.roles[0].code
        return RoleType.EMPLOYEE.value

    def has_permission(self, permission_code: str) -> bool:
        """Evaluates whether user has the specified permission."""
        if self.is_owner:
            return True
        for role in self.roles:
            for perm in role.permissions:
                if perm.code == permission_code or perm.code == "*":
                    return True
        return False
