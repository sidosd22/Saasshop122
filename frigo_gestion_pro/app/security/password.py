"""
Password Security Module Alias
"""
from frigo_gestion_pro.app.security.hasher import (
    PasswordManager,
    hash_password,
    verify_password,
)

__all__ = ["PasswordManager", "hash_password", "verify_password"]
