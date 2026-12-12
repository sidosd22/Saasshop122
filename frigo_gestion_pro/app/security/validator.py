"""
Input Validation and Business Constraints Enforcement
"""
import re
from datetime import date
from typing import Any, Optional
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import math

from frigo_gestion_pro.app.utils.text import strip_bidi_controls


class ValidationError(Exception):
    """Raised when user input or entity violates business constraints."""
    def __init__(self, field: str, message: str):
        super().__init__(f"Validation failed for '{field}': {message}")
        self.field = field
        self.message = message


def validate_required_string(value: Optional[str], field_name: str, min_len: int = 1, max_len: int = 255) -> str:
    if not value or not isinstance(value, str):
        raise ValidationError(field_name, "This field is required.")
    stripped = strip_bidi_controls(value).strip()
    if len(stripped) < min_len:
        raise ValidationError(field_name, f"Must be at least {min_len} characters.")
    if len(stripped) > max_len:
        raise ValidationError(field_name, f"Cannot exceed {max_len} characters.")
    return stripped


def validate_positive_number(value: Any, field_name: str, allow_zero: bool = False) -> Decimal:
    """Validate a finite numeric input without passing through binary float.

    Returning Decimal is intentional: financial quantities and business rates must
    retain their exact decimal representation from input through persistence.
    """
    if isinstance(value, bool):
        raise ValidationError(field_name, "Must be a valid numerical value.")
    try:
        val = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError, AttributeError):
        raise ValidationError(field_name, "Must be a valid numerical value.")

    if not val.is_finite():
        raise ValidationError(field_name, "Must be a finite numerical value.")
    if allow_zero:
        if val < Decimal("0"):
            raise ValidationError(field_name, "Cannot be negative.")
    else:
        if val <= Decimal("0"):
            raise ValidationError(field_name, "Must be strictly greater than 0.")
    return val


def validate_percentage(value: Any, field_name: str) -> Decimal:
    val = validate_positive_number(value, field_name, allow_zero=True)
    if val > Decimal("100"):
        raise ValidationError(field_name, "Percentage cannot exceed 100%.")
    return val


def validate_phone(phone: Optional[str], field_name: str = "phone") -> Optional[str]:
    if not phone:
        return None
    cleaned = re.sub(r"[\s\-\.\(\)]", "", str(phone))
    if len(cleaned) < 8 or len(cleaned) > 20:
        raise ValidationError(field_name, "Invalid telephone number format.")
    return str(phone).strip()
