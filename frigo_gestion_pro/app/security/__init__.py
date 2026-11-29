"""
Security package initialization
"""
from frigo_gestion_pro.app.security.hasher import hash_password, verify_password
from frigo_gestion_pro.app.security.permissions import (
    Permissions,
    ROLE_PERMISSIONS_MATRIX,
    PermissionDeniedError,
    require_permission,
)
from frigo_gestion_pro.app.security.hardware import get_machine_id
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_required_string,
    validate_positive_number,
    validate_percentage,
    validate_phone,
)

__all__ = [
    "hash_password",
    "verify_password",
    "Permissions",
    "ROLE_PERMISSIONS_MATRIX",
    "PermissionDeniedError",
    "require_permission",
    "get_machine_id",
    "ValidationError",
    "validate_required_string",
    "validate_positive_number",
    "validate_percentage",
    "validate_phone",
]
