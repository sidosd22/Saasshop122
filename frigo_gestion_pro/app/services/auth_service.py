"""
Authentication, Authorization, and User Management Service
"""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.database.base import utcnow_naive
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.user import Permission, Role, User, user_roles
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.user_repository import UserRepository
from frigo_gestion_pro.app.security import session as _session
from frigo_gestion_pro.app.security.hasher import hash_password, verify_password
from frigo_gestion_pro.app.security.permissions import (
    PermissionDeniedError,
    Permissions,
    ROLE_PERMISSIONS_MATRIX,
    require_permission,
)
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_required_string,
)
from frigo_gestion_pro.app.utils.logger import logger


class AuthService:
    """Handles authentication, session user context, and user/role administration."""

    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_MINUTES = 15

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.user_repo = UserRepository()
        self.audit_repo = AuditRepository()
        self.current_user: Optional[User] = None

    def has_users(self) -> bool:
        """Returns True if any user account is registered in the database."""
        with self.db.session_scope() as session:
            count = self.user_repo.count(session)
            return count > 0

    def is_first_run_setup_required(self) -> bool:
        """Returns True if first-run setup is required."""
        return not self.has_users()

    def is_system_initialized(self) -> bool:
        """Checks if initial setup wizard has been executed (owner account exists)."""
        return self.has_users()

    def setup_initial_owner(
        self,
        username: str,
        password: str,
        full_name: str,
        phone: Optional[str] = None,
        email: Optional[str] = None,
    ) -> User:
        return self.register_initial_owner(
            username=username,
            password=password,
            full_name=full_name,
            email=email,
            phone=phone,
        )


    def _ensure_default_roles_and_permissions(self, session: Session) -> None:
        """Seeds standard system roles (OWNER, MANAGER, EMPLOYEE) and permissions if missing.

        Idempotent: safe to call on every startup, not just first-run — it
        skips permissions/roles that already exist and re-syncs each role's
        permission set from ROLE_PERMISSIONS_MATRIX, so upgrades that add new
        Permissions entries self-heal on existing installations.
        """
        # 1. Seed Permissions
        existing_perm_codes = {p.code for p in self.user_repo.get_all_permissions(session)}
        for perm in Permissions:
            if perm.value != "*" and perm.value not in existing_perm_codes:
                cat = perm.value.split(".")[0].upper() if "." in perm.value else "SYSTEM"
                p_obj = Permission(code=perm.value, category=cat, description=f"Permission for {perm.value}")
                session.add(p_obj)
        session.flush()

        # 2. Seed Roles
        all_perms_map = {p.code: p for p in self.user_repo.get_all_permissions(session)}

        role_defs = [
            ("OWNER", "Propriétaire", "مالك النظام", "Accès complet absolu"),
            ("MANAGER", "Gestionnaire", "مدير", "Gestion commerciale, stocks et facturation"),
            ("EMPLOYEE", "Employé Frigo", "عامل مستودع", "Entrées/sorties et relevés techniques"),
        ]

        for code, name_fr, name_ar, desc in role_defs:
            role = self.user_repo.get_role_by_code(session, code)
            if not role:
                role = Role(code=code, name_fr=name_fr, name_ar=name_ar, description=desc)
                session.add(role)
                session.flush()

            # Attach permissions
            target_perms = ROLE_PERMISSIONS_MATRIX.get(code, [])
            if Permissions.ALL in target_perms:
                role.permissions = list(all_perms_map.values())
            else:
                role.permissions = [all_perms_map[p.value] for p in target_perms if p.value in all_perms_map]
        session.flush()

    def register_initial_owner(
        self,
        username: str,
        password: str,
        full_name: str,
        email: Optional[str] = None,
        phone: Optional[str] = None,
    ) -> User:
        """
        Creates the first OWNER superuser during system first-run setup.
        """
        username_clean = validate_required_string(username, "username", min_len=3, max_len=50)
        password_clean = validate_required_string(password, "password", min_len=8)
        full_name_clean = validate_required_string(full_name, "full_name", min_len=2)

        with self.db.session_scope() as session:
            if self.user_repo.count(session) > 0:
                raise ValidationError("system", "The system is already initialized. Please log in.")

            self._ensure_default_roles_and_permissions(session)
            owner_role = self.user_repo.get_role_by_code(session, "OWNER")
            if not owner_role:
                raise RuntimeError("Failed to initialize OWNER role.")

            hashed = hash_password(password_clean)
            user = User(
                username=username_clean,
                password_hash=hashed,
                full_name=full_name_clean,
                email=email.strip() if email else None,
                phone=phone.strip() if phone else None,
                is_active=True,
                is_superuser=True,
            )
            user.roles.append(owner_role)
            self.user_repo.add(session, user)

            # Audit
            audit = AuditLog(
                user_id=user.id,
                username=user.username,
                action="INITIAL_SETUP",
                entity="SYSTEM",
                entity_id="1",
                details=f"Initial OWNER account '{user.username}' created.",
            )
            self.audit_repo.add(session, audit)
            logger.info(f"System initialized with OWNER user: {user.username}")
            
            # Detach user representation for return
            session.expunge(user)
            return user

    def sync_permission_catalog(self) -> None:
        """Public, idempotent entry point to refresh the roles/permissions
        catalog. Call on every application startup (after the initial
        owner may already exist) so newly-added Permissions entries get
        seeded and role assignments stay in sync with ROLE_PERMISSIONS_MATRIX.
        No-ops safely if the system has not been initialized yet.
        """
        with self.db.session_scope() as session:
            if self.user_repo.count(session) == 0:
                return
            self._ensure_default_roles_and_permissions(session)

    def authenticate(self, username: str, password: str) -> Optional[User]:
        """
        Validates credentials and sets active user context.
        """
        if not username or not password:
            return None

        with self.db.session_scope() as session:
            user = self.user_repo.get_by_username(session, username.strip())
            if not user or not user.is_active:
                logger.warning(f"Failed authentication attempt for username: {username}")
                return None

            now = utcnow_naive()
            if user.locked_until and user.locked_until > now:
                remaining = int((user.locked_until - now).total_seconds() // 60) + 1
                logger.warning(
                    f"Login blocked for user '{username}': account locked for {remaining} more minute(s)."
                )
                return None

            if not verify_password(password, user.password_hash):
                user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
                if user.failed_login_attempts >= self.MAX_FAILED_ATTEMPTS:
                    user.locked_until = now + timedelta(minutes=self.LOCKOUT_MINUTES)
                    logger.warning(
                        f"User '{username}' locked out for {self.LOCKOUT_MINUTES} minutes "
                        f"after {user.failed_login_attempts} failed attempts."
                    )
                else:
                    logger.warning(f"Invalid password for user: {username}")
                return None

            user.failed_login_attempts = 0
            user.locked_until = None
            user.last_login_at = utcnow_naive()
            
            # Audit login
            audit = AuditLog(
                user_id=user.id,
                username=user.username,
                action="LOGIN",
                entity="AUTH",
                entity_id=str(user.id),
                details="Successful user login.",
            )
            self.audit_repo.add(session, audit)
            
            # Eagerly load roles & permissions before expunging
            _ = [r.permissions for r in user.roles]
            session.expunge(user)
            self.current_user = user
            _session.set_current_user(user)
            logger.info(f"User '{user.username}' logged in successfully.")
            return user

    def logout(self) -> None:
        """Clears active session context."""
        if self.current_user:
            logger.info(f"User '{self.current_user.username}' logged out.")
            self.current_user = None
        _session.clear_current_user()

    def change_password(
        self,
        user_id: Optional[int] = None,
        username: Optional[str] = None,
        old_password: Optional[str] = None,
        new_password: str = "",
        operator_user: Optional[User] = None,
        operator_username: Optional[str] = None,
    ) -> bool:
        """Changes user password after old password verification.

        Target user may be identified by `user_id` or by `username` (an
        administrator resetting another account's password typically only
        knows the username).
        """
        validate_required_string(new_password, "new_password", min_len=8)
        if user_id is None and not username:
            raise ValidationError("user", "user_id or username is required.")

        with self.db.session_scope() as session:
            if user_id is not None:
                user = self.user_repo.get_by_id(session, user_id)
            else:
                user = self.user_repo.get_by_username(session, username.strip())
            if not user:
                raise ValidationError("user", "User not found.")

            operator = _session.get_current_user()  # caller-supplied operator objects are never trusted
            is_self_service = bool(operator and operator.id == user.id)

            if is_self_service:
                # Changing one's own password always requires the current one.
                # Superuser status must not bypass this: an unattended, logged-in
                # owner session would otherwise let anyone take over the account.
                if not verify_password(old_password or "", user.password_hash):
                    raise ValidationError("old_password", "Current password does not match.")
            else:
                # Resetting someone else's password requires explicit user-management rights.
                if not operator or not operator.has_permission(Permissions.EMPLOYEES_MANAGE):
                    raise PermissionDeniedError(
                        Permissions.EMPLOYEES_MANAGE.value,
                        "Only an authorized manager can reset another user's password."
                    )
                # Only a superuser may reset another superuser's password.
                if user.is_superuser and not operator.is_superuser:
                    raise PermissionDeniedError(
                        Permissions.EMPLOYEES_MANAGE.value,
                        "Only a superuser can reset another superuser's password."
                    )

            user.password_hash = hash_password(new_password)
            user.failed_login_attempts = 0
            user.locked_until = None
            audit = AuditLog(
                user_id=operator.id if operator else user.id,
                username=operator.username if operator else (operator_username or user.username),
                action="PASSWORD_CHANGE",
                entity="USER",
                entity_id=str(user.id),
                details=f"Password updated for user '{user.username}'.",
            )
            self.audit_repo.add(session, audit)
            return True

    @require_permission(Permissions.EMPLOYEES_MANAGE)
    def create_user(
        self,
        username: str,
        password: str,
        full_name: str,
        role_codes: List[str],
        email: Optional[str] = None,
        phone: Optional[str] = None,
        operator_user: Optional[User] = None,
    ) -> User:
        """Creates a new employee or manager account."""
        username_clean = validate_required_string(username, "username", min_len=3, max_len=50)
        password_clean = validate_required_string(password, "password", min_len=8)
        full_name_clean = validate_required_string(full_name, "full_name", min_len=2)

        with self.db.session_scope() as session:
            existing = self.user_repo.get_by_username(session, username_clean)
            if existing:
                raise ValidationError("username", f"Username '{username_clean}' already exists.")

            user = User(
                username=username_clean,
                password_hash=hash_password(password_clean),
                full_name=full_name_clean,
                email=email.strip() if email else None,
                phone=phone.strip() if phone else None,
                is_active=True,
                is_superuser=("OWNER" in role_codes),
            )

            for code in role_codes:
                role = self.user_repo.get_role_by_code(session, code)
                if role:
                    user.roles.append(role)

            self.user_repo.add(session, user)

            operator = _session.get_current_user()  # caller-supplied operator objects are never trusted
            audit = AuditLog(
                user_id=operator.id if operator else user.id,
                username=operator.username if operator else user.username,
                action="CREATE_USER",
                entity="USER",
                entity_id=str(user.id),
                details=f"Created user '{user.username}' with roles {role_codes}.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(user)
            return user

    def get_all_users(self) -> List[User]:
        with self.db.session_scope() as session:
            users = self.user_repo.get_all_with_roles(session)
            for u in users:
                session.expunge(u)
            return users

    def get_all_roles(self) -> List[Role]:
        with self.db.session_scope() as session:
            roles = self.user_repo.get_all_roles(session)
            for r in roles:
                session.expunge(r)
            return roles

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        with self.db.session_scope() as session:
            user = self.user_repo.get_by_id(session, user_id)
            if user:
                session.expunge(user)
            return user

    def get_user_by_username(self, username: str) -> Optional[User]:
        with self.db.session_scope() as session:
            user = self.user_repo.get_by_username(session, username)
            if user:
                session.expunge(user)
            return user

    @require_permission(Permissions.EMPLOYEES_MANAGE)
    def deactivate_user(self, user_id: int, operator_user: Optional[User] = None, operator_username: Optional[str] = None) -> bool:
        with self.db.session_scope() as session:
            user = self.user_repo.get_by_id(session, user_id)
            if not user:
                return False
            user.is_active = False
            operator = _session.get_current_user()  # caller-supplied operator objects are never trusted
            operator_label = operator.username if operator else (operator_username or "SYSTEM")
            audit = AuditLog(
                user_id=operator.id if operator else None,
                username=operator_label,
                action="DEACTIVATE_USER",
                entity="USER",
                entity_id=str(user.id),
                details=f"User '{user.username}' was deactivated.",
            )
            self.audit_repo.add(session, audit)
            return True
