"""
Licensing system package initialization
"""
from frigo_gestion_pro.app.licensing.crypto import (
    VENDOR_PUBLIC_KEY_B64,
    VENDOR_PUBLIC_KEY_RAW_B64,
    verify_license_signature,
)
from frigo_gestion_pro.app.licensing.validator import (
    LicenseInfo,
    LicenseValidationError,
    parse_and_validate_license,
)
from frigo_gestion_pro.app.licensing.manager import LicenseManager

__all__ = [
    "VENDOR_PUBLIC_KEY_B64",
    "VENDOR_PUBLIC_KEY_RAW_B64",
    "verify_license_signature",
    "LicenseInfo",
    "LicenseValidationError",
    "parse_and_validate_license",
    "LicenseManager",
]
