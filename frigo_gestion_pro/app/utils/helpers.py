"""
Frigo Gestion Pro - Utilities and Formatting Helper Functions
Supports dynamic multi-country currencies, number localization, date formatting, and type casting.
"""
import hashlib
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, Optional, Union


# Global dynamic formatting context (updated automatically by SettingsService)
_ACTIVE_FORMAT_CONTEXT: Dict[str, Any] = {
    "currency_code": "DZD",
    "currency_symbol_fr": "DA",
    "currency_symbol_ar": "د.ج",
    "currency_symbol_en": "DZD",
    "date_format": "DD/MM/YYYY",
    "decimal_separator": ",",
    "thousands_separator": " ",
    "active_language": "fr",
}


def configure_formatting_context(
    currency_code: Optional[str] = None,
    currency_symbol_fr: Optional[str] = None,
    currency_symbol_ar: Optional[str] = None,
    currency_symbol_en: Optional[str] = None,
    date_format: Optional[str] = None,
    decimal_separator: Optional[str] = None,
    thousands_separator: Optional[str] = None,
    active_language: Optional[str] = None,
) -> None:
    """Updates the active application formatting context."""
    if currency_code is not None:
        _ACTIVE_FORMAT_CONTEXT["currency_code"] = currency_code
    if currency_symbol_fr is not None:
        _ACTIVE_FORMAT_CONTEXT["currency_symbol_fr"] = currency_symbol_fr
    if currency_symbol_ar is not None:
        _ACTIVE_FORMAT_CONTEXT["currency_symbol_ar"] = currency_symbol_ar
    if currency_symbol_en is not None:
        _ACTIVE_FORMAT_CONTEXT["currency_symbol_en"] = currency_symbol_en
    if date_format is not None:
        _ACTIVE_FORMAT_CONTEXT["date_format"] = date_format
    if decimal_separator is not None:
        _ACTIVE_FORMAT_CONTEXT["decimal_separator"] = decimal_separator
    if thousands_separator is not None:
        _ACTIVE_FORMAT_CONTEXT["thousands_separator"] = thousands_separator
    if active_language is not None:
        _ACTIVE_FORMAT_CONTEXT["active_language"] = active_language


def _ltr_isolate(value: str) -> str:
    """Keeps numeric/currency runs in logical left-to-right order inside RTL text."""
    return f"\u2066{value}\u2069"



def currency_code() -> str:
    """Return the active ISO 4217 currency code."""
    return str(_ACTIVE_FORMAT_CONTEXT.get("currency_code") or "DZD")


def currency_symbol(locale: Optional[str] = None) -> str:
    """Return the active currency symbol for the selected UI language."""
    locale = locale or _ACTIVE_FORMAT_CONTEXT.get("active_language", "fr")
    if locale == "ar":
        return str(_ACTIVE_FORMAT_CONTEXT.get("currency_symbol_ar") or currency_code())
    if locale == "en":
        return str(_ACTIVE_FORMAT_CONTEXT.get("currency_symbol_en") or currency_code())
    return str(_ACTIVE_FORMAT_CONTEXT.get("currency_symbol_fr") or currency_code())


def currency_label(locale: Optional[str] = None) -> str:
    """Human-readable dynamic currency label, suitable for UI/table headers."""
    return f"{currency_code()} ({currency_symbol(locale)})"

def format_currency(
    amount: Union[float, int, Decimal, None],
    locale: Optional[str] = None,
    symbol: Optional[str] = None,
) -> str:
    """
    Formats monetary amounts dynamically according to country currency configuration.
    Examples:
    - French (DZ): '12 500,00 DA'
    - Arabic (DZ): '12,500.00 د.ج'
    - French (MA): '12 500,00 DH'
    - French (SN): '12 500,00 FCFA'
    - Arabic (SA): '12,500.00 ر.س'
    """
    if amount is None:
        amount = 0.0
    try:
        val = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except Exception as exc:
        raise ValueError("Invalid monetary amount.") from exc
    if not val.is_finite():
        raise ValueError("Invalid monetary amount.")
    locale = locale or _ACTIVE_FORMAT_CONTEXT.get("active_language", "fr")

    if symbol is not None:
        sym = symbol
    elif locale == "ar":
        sym = _ACTIVE_FORMAT_CONTEXT.get("currency_symbol_ar", "د.ج")
    elif locale == "en":
        sym = _ACTIVE_FORMAT_CONTEXT.get("currency_symbol_en", _ACTIVE_FORMAT_CONTEXT.get("currency_code", "DZD"))
    else:
        sym = _ACTIVE_FORMAT_CONTEXT.get("currency_symbol_fr", "DA")

    if locale == "ar":
        formatted_num = f"{val:,.2f}"
        return _ltr_isolate(f"{formatted_num} {sym}")
    elif locale == "en":
        formatted_num = f"{val:,.2f}"
        return _ltr_isolate(f"{formatted_num} {sym}")
    else:
        # Standard French number formatting
        formatted_num = f"{val:,.2f}".replace(",", " ").replace(".", ",")
        return f"{formatted_num} {sym}"


def format_weight(weight_kg: Union[float, int, Decimal, None], locale: Optional[str] = None) -> str:
    """Formats weight in kilograms with locale unit suffix."""
    if weight_kg is None:
        weight_kg = 0.0
    val = float(weight_kg)
    locale = locale or _ACTIVE_FORMAT_CONTEXT.get("active_language", "fr")
    if locale == "ar":
        return _ltr_isolate(f"{val:,.2f} كغ")
    elif locale == "en":
        return _ltr_isolate(f"{val:,.2f} kg")
    return f"{val:,.2f}".replace(",", " ").replace(".", ",") + " kg"


def format_date(dt: Union[date, datetime, str, None], locale: Optional[str] = None, fmt: Optional[str] = None) -> str:
    """Formats date/datetime according to active date format or standard."""
    if dt is None:
        return "-"
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt)
        except ValueError:
            return dt

    locale = locale or _ACTIVE_FORMAT_CONTEXT.get("active_language", "fr")
    active_pattern = fmt or _ACTIVE_FORMAT_CONTEXT.get("date_format", "DD/MM/YYYY")
    is_iso = active_pattern.upper().startswith("YYYY")

    if isinstance(dt, datetime):
        if is_iso:
            rendered = dt.strftime("%Y-%m-%d %H:%M")
        else:
            rendered = dt.strftime("%d/%m/%Y %H:%M")
        return _ltr_isolate(rendered) if locale == "ar" else rendered
    elif isinstance(dt, date):
        if is_iso:
            rendered = dt.strftime("%Y-%m-%d")
        else:
            rendered = dt.strftime("%d/%m/%Y")
        return _ltr_isolate(rendered) if locale == "ar" else rendered
    return str(dt)


def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely parses float with comma/dot normalization."""
    if value is None:
        return default
    try:
        if isinstance(value, str):
            clean = value.strip().replace(" ", "").replace(",", ".")
            return float(clean)
        return float(value)
    except (ValueError, TypeError):
        return default


def safe_int(value: Any, default: int = 0) -> int:
    """Safely parses int."""
    if value is None:
        return default
    try:
        if isinstance(value, str):
            clean = value.strip().replace(" ", "")
            return int(float(clean))
        return int(value)
    except (ValueError, TypeError):
        return default


def calculate_sha256(filepath: Union[str, Path]) -> str:
    """Computes SHA-256 checksum of a file."""
    sha256 = hashlib.sha256()
    path = Path(filepath)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {filepath}")

    with open(path, "rb") as f:
        while chunk := f.read(65536):
            sha256.update(chunk)
    return sha256.hexdigest()
