"""
License Validation and Machine ID Binding
"""
import base64
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from frigo_gestion_pro.app.licensing.crypto import (
    VENDOR_PUBLIC_KEY_RAW_B64,
    verify_license_signature,
)
from frigo_gestion_pro.app.security.hardware import get_machine_id


@dataclass
class LicenseInfo:
    license_id: str
    customer_name: str
    company_name: str
    edition: str
    issued_at: datetime
    expires_at: datetime
    machine_id: str
    features: List[str]
    is_valid: bool
    status: str
    error_message: Optional[str] = None
    max_chambers: int = 20


class LicenseValidationError(Exception):
    """Raised when license validation fails."""
    pass


def parse_and_validate_license(
    raw_license_str: str,
    target_machine_id: Optional[str] = None,
    public_key_b64: Optional[str] = None,
) -> LicenseInfo:
    """
    Parses and cryptographically validates a license string.
    Expected license format: JSON containing 'payload' and 'signature' (or base64 armored string).
    """
    if not raw_license_str or not raw_license_str.strip():
        raise LicenseValidationError("License data is empty.")

    current_machine_id = target_machine_id or get_machine_id()
    effective_pub_key = public_key_b64 or VENDOR_PUBLIC_KEY_RAW_B64

    # Handle optional base64 wrapping
    license_content = raw_license_str.strip()
    if not license_content.startswith("{"):
        try:
            decoded = base64.b64decode(license_content.encode("utf-8"), validate=True).decode("utf-8")
            if decoded.lstrip().startswith("{"):
                license_content = decoded
        except (ValueError, UnicodeDecodeError):
            # Keep the original content so JSON parsing below returns the
            # authoritative validation error.
            pass

    try:
        data = json.loads(license_content)
    except json.JSONDecodeError as err:
        raise LicenseValidationError(f"Invalid license format: {err}")

    if "payload" not in data or "signature" not in data:
        raise LicenseValidationError("License is missing required cryptographic payload or signature.")

    payload = data["payload"]
    signature_b64 = data["signature"]

    # 1. Cryptographic Signature Verification
    if not verify_license_signature(payload, signature_b64, effective_pub_key):
        raise LicenseValidationError("Invalid cryptographic signature: License is forged or corrupted.")

    # 2. Extract payload fields
    required_fields = ["license_id", "customer_name", "company_name", "edition", "issued_at", "expires_at", "machine_id", "features"]
    for field in required_fields:
        if field not in payload:
            raise LicenseValidationError(f"License payload is missing mandatory field '{field}'.")

    # 3. Parse and check dates
    try:
        issued_at = datetime.fromisoformat(payload["issued_at"])
        expires_at = datetime.fromisoformat(payload["expires_at"])
    except (ValueError, TypeError) as err:
        raise LicenseValidationError(f"Malformed date in license payload: {err}")

    # Normalize aware timestamps to UTC before comparison. Stripping tzinfo
    # without conversion would shift the effective activation/expiry time.
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    check_issued = (
        issued_at.astimezone(timezone.utc).replace(tzinfo=None)
        if issued_at.tzinfo is not None
        else issued_at
    )
    check_expires = (
        expires_at.astimezone(timezone.utc).replace(tzinfo=None)
        if expires_at.tzinfo is not None
        else expires_at
    )
    if check_issued > now_utc:
        raise LicenseValidationError(
            f"License is not active yet; it starts on {issued_at.strftime('%Y-%m-%d %H:%M:%S UTC')}."
        )
    if check_expires < now_utc:
        raise LicenseValidationError(f"License expired on {expires_at.strftime('%Y-%m-%d %H:%M:%S UTC')}.")
    if check_expires < check_issued:
        raise LicenseValidationError("License expiry date cannot be earlier than its issue date.")

    # 4. Verify Machine ID Hardware Binding (Strict: No Wildcards)
    license_machine_id = str(payload["machine_id"]).strip().upper()
    if not license_machine_id or license_machine_id == "*":
        raise LicenseValidationError("License must be bound to an explicit machine ID; wildcard machine IDs are forbidden.")
    if license_machine_id != current_machine_id.upper():
        raise LicenseValidationError(
            f"Machine ID mismatch. License is bound to '{license_machine_id}', but this system is '{current_machine_id}'."
        )

    raw_max_chambers = payload.get("max_chambers", 20)
    try:
        max_chambers = int(raw_max_chambers)
    except (TypeError, ValueError) as err:
        raise LicenseValidationError(f"Invalid max_chambers value: {err}")
    if max_chambers < 1:
        raise LicenseValidationError("License max_chambers must be at least 1.")

    # 5. Features (Strict: Explicit list required, no wildcard elevation)
    raw_features = payload.get("features", [])
    if isinstance(raw_features, str):
        features = [f.strip() for f in raw_features.split(",") if f.strip()]
    elif isinstance(raw_features, list):
        features = [str(f).strip() for f in raw_features if str(f).strip()]
    else:
        raise LicenseValidationError("License features must be an explicit list or comma-separated string.")

    # Never accept wildcard/edition tokens as feature grants. The signed
    # license must enumerate the modules explicitly.
    forbidden_feature_tokens = {"*", "ALL", "ALL_FEATURES", "ENTERPRISE", "PRO", "FULL"}
    normalized_features = {f.upper() for f in features}
    forbidden = normalized_features.intersection(forbidden_feature_tokens)
    if forbidden:
        raise LicenseValidationError(
            "License contains forbidden wildcard/edition feature token(s): " + ", ".join(sorted(forbidden))
        )

    return LicenseInfo(
        license_id=payload["license_id"],
        customer_name=payload["customer_name"],
        company_name=payload["company_name"],
        edition=payload.get("edition", "COMMERCIAL"),
        issued_at=issued_at,
        expires_at=expires_at,
        machine_id=license_machine_id,
        features=features,
        is_valid=True,
        status="ACTIVE",
        max_chambers=max_chambers,
    )


class LicenseValidator:
    """Helper facade for key generation, signing, and verification."""

    @staticmethod
    def generate_signing_key_pair() -> Tuple[str, str]:
        from frigo_gestion_pro.app.licensing.crypto import generate_ed25519_keypair
        return generate_ed25519_keypair()

    @staticmethod
    def issue_license_key(
        private_key: str,
        customer_name: str,
        company_name: str,
        machine_id: str,
        edition: str = "ENTERPRISE",
        expires_at: Optional[str] = None,
        max_chambers: int = 20,
        features: Optional[List[str]] = None,
    ) -> str:
        from frigo_gestion_pro.app.licensing.crypto import sign_license_payload
        import uuid
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        exp_str = expires_at or "2099-12-31"
        try:
            expiry_date = datetime.strptime(exp_str, "%Y-%m-%d").date()
        except (TypeError, ValueError) as err:
            raise ValueError("expires_at must use YYYY-MM-DD format") from err
        issue_date = datetime.now(timezone.utc).date()
        if expiry_date < issue_date:
            raise ValueError("expires_at cannot be earlier than the issue date")
        if not str(machine_id).strip() or str(machine_id).strip() == "*":
            raise ValueError("machine_id must be an explicit machine identifier")
        if int(max_chambers) < 1:
            raise ValueError("max_chambers must be at least 1")
        payload = {
            "license_id": f"LIC-{uuid.uuid4().hex[:8].upper()}",
            "customer_name": customer_name,
            "company_name": company_name,
            "edition": edition,
            "issued_at": f"{now_str}T00:00:00",
            "expires_at": f"{exp_str}T23:59:59",
            "machine_id": machine_id,
            "max_chambers": max_chambers,
            "features": features or ["STORAGE", "INVOICING", "HACCP", "ACCOUNTING", "BACKUPS"],
        }
        sig = sign_license_payload(payload, private_key)
        bundle = {"payload": payload, "signature": sig}
        return base64.b64encode(json.dumps(bundle).encode("utf-8")).decode("utf-8")

    @staticmethod
    def validate_license_key(
        license_key_str: str,
        public_key: Optional[str] = None,
        expected_machine_id: Optional[str] = None,
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        try:
            info = parse_and_validate_license(
                raw_license_str=license_key_str,
                target_machine_id=expected_machine_id,
                public_key_b64=public_key,
            )
            # return success and payload dictionary
            return True, {
                "license_id": info.license_id,
                "customer_name": info.customer_name,
                "company_name": info.company_name,
                "edition": info.edition,
                "expires_at": info.expires_at.isoformat(),
                "machine_id": info.machine_id,
                "max_chambers": info.max_chambers,
                "features": info.features,
            }
        except Exception as e:
            return False, None

