"""
Vendor-side licence issuing (no user interface).

Everything here signs licences with the vendor PRIVATE key. That key stays on the
vendor's computer, outside the project folder, and is never part of a delivery:
the customer application only contains the matching PUBLIC key.
"""

import base64
import csv
import json
import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from frigo_gestion_pro.app.licensing import crypto as app_crypto
from frigo_gestion_pro.app.licensing.crypto import generate_ed25519_keypair
from frigo_gestion_pro.app.licensing.validator import (
    LicenseValidationError,
    LicenseValidator,
    parse_and_validate_license,
)

MACHINE_ID_PATTERN = re.compile(r"^FGP(-[0-9A-F]{4}){4}$")
DEFAULT_FEATURES = ["STORAGE", "INVOICING", "HACCP", "ACCOUNTING", "BACKUPS"]
DEFAULT_EDITION = "ENTERPRISE"
DEFAULT_EXPIRY = "2099-12-31"
DEFAULT_MAX_CHAMBERS = 20
CSV_FIELDS = [
    "issued_at_utc",
    "license_id",
    "customer_name",
    "company_name",
    "machine_id",
    "edition",
    "expires_on",
    "max_chambers",
    "features",
]


class LicenceAdminError(Exception):
    """A message the vendor can read as it is in the dashboard."""


def default_home() -> Path:
    """Folder for the key reference, the licence history and exports. It lives outside the project."""
    return Path.home() / "FrigoVendor"


def normalise_machine_id(value: str) -> str:
    cleaned = re.sub(r"\s+", "", value or "").upper()
    if not MACHINE_ID_PATTERN.match(cleaned):
        raise LicenceAdminError(
            "Identifiant machine incorrect. Copiez-le exactement depuis l'écran d'activation "
            "du client, au format FGP-XXXX-XXXX-XXXX-XXXX."
        )
    return cleaned


# --- Keys ---------------------------------------------------------------------

def read_private_key_text(text: str) -> str:
    """Returns the raw 32-byte private key as base64, from a raw base64 text or a PEM text."""
    content = text.strip()
    if content.startswith("-----BEGIN"):
        try:
            key = serialization.load_pem_private_key(content.encode("utf-8"), password=None)
        except (TypeError, ValueError) as err:
            raise LicenceAdminError("Clé PEM illisible, ou protégée par un mot de passe.") from err
        if not isinstance(key, ed25519.Ed25519PrivateKey):
            raise LicenceAdminError("Cette clé n'est pas une clé Ed25519.")
        raw = key.private_bytes(
            serialization.Encoding.Raw,
            serialization.PrivateFormat.Raw,
            serialization.NoEncryption(),
        )
    else:
        try:
            raw = base64.b64decode("".join(content.split()), validate=True)
        except ValueError as err:
            raise LicenceAdminError("Le fichier de clé doit contenir la clé en base64 ou en PEM.") from err
    if len(raw) != 32:
        raise LicenceAdminError("La clé privée doit faire 32 octets (format Ed25519).")
    return base64.b64encode(raw).decode("ascii")


def load_private_key(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as err:
        raise LicenceAdminError(f"Impossible de lire le fichier de clé : {err}") from err
    return read_private_key_text(text)


def public_keys_for(private_raw_b64: str) -> Tuple[str, str]:
    """Returns the (raw, DER) base64 public keys that belong to a raw base64 private key."""
    try:
        private = ed25519.Ed25519PrivateKey.from_private_bytes(
            base64.b64decode(private_raw_b64, validate=True)
        )
    except ValueError as err:
        raise LicenceAdminError("Clé privée invalide.") from err
    public = private.public_key()
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    der = public.public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return base64.b64encode(raw).decode("ascii"), base64.b64encode(der).decode("ascii")


def matches_application(private_raw_b64: str) -> bool:
    """True when the application, as it is in the source, accepts licences signed with this key."""
    raw_public, _der = public_keys_for(private_raw_b64)
    return raw_public == app_crypto.VENDOR_PUBLIC_KEY_RAW_B64


def create_key_pair(path: Path) -> Tuple[str, str, str]:
    """
    Writes a NEW private key file and never overwrites one.
    Returns (private raw, public raw, public DER), all base64.
    """
    private_raw, _public = generate_ed25519_keypair()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as handle:
            handle.write(private_raw + "\n")
    except FileExistsError as err:
        raise LicenceAdminError(f"Ce fichier existe déjà : {path.name}. Choisissez un autre nom.") from err
    except OSError as err:
        raise LicenceAdminError(f"Impossible d'écrire la clé : {err}") from err
    raw_public, der_public = public_keys_for(private_raw)
    return private_raw, raw_public, der_public


def read_key_path(home: Path) -> Optional[Path]:
    try:
        data = json.loads((home / "config.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    value = data.get("key_path") if isinstance(data, dict) else None
    return Path(value) if isinstance(value, str) and value else None


def write_key_path(home: Path, key_path: Path) -> None:
    try:
        home.mkdir(parents=True, exist_ok=True)
        config = {"key_path": str(key_path)}
        (home / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        # The key still works for this session; only the reminder of its location is lost.
        pass


# --- Licences -----------------------------------------------------------------

@dataclass
class LicenceRequest:
    customer_name: str
    company_name: str
    machine_id: str
    edition: str = DEFAULT_EDITION
    expires_on: str = DEFAULT_EXPIRY
    max_chambers: int = DEFAULT_MAX_CHAMBERS
    features: List[str] = field(default_factory=lambda: list(DEFAULT_FEATURES))

    def checked(self) -> "LicenceRequest":
        """Returns a cleaned copy. Raises LicenceAdminError naming the first problem found."""
        customer = self.customer_name.strip()
        company = self.company_name.strip()
        edition = self.edition.strip().upper()
        if not customer:
            raise LicenceAdminError("Indiquez le nom du client.")
        if not company:
            raise LicenceAdminError("Indiquez le nom de la société.")
        if not edition:
            raise LicenceAdminError("Indiquez l'édition de la licence.")
        if not self.features:
            raise LicenceAdminError("Cochez au moins un module.")
        if not 1 <= int(self.max_chambers) <= 999:
            raise LicenceAdminError("Le nombre de chambres doit être compris entre 1 et 999.")
        try:
            expiry = date.fromisoformat(self.expires_on)
        except (TypeError, ValueError) as err:
            raise LicenceAdminError("La date d'expiration doit être au format AAAA-MM-JJ.") from err
        if expiry < datetime.now(timezone.utc).date():
            raise LicenceAdminError("La date d'expiration est déjà passée.")
        return LicenceRequest(
            customer_name=customer,
            company_name=company,
            machine_id=normalise_machine_id(self.machine_id),
            edition=edition,
            expires_on=expiry.isoformat(),
            max_chambers=int(self.max_chambers),
            features=list(self.features),
        )


@dataclass(frozen=True)
class IssuedLicence:
    licence_key: str
    record: Dict[str, object]


def issue_licence(private_raw_b64: str, request: LicenceRequest) -> IssuedLicence:
    request = request.checked()
    raw_public, _der = public_keys_for(private_raw_b64)
    try:
        licence_key = LicenseValidator.issue_license_key(
            private_key=private_raw_b64,
            customer_name=request.customer_name,
            company_name=request.company_name,
            machine_id=request.machine_id,
            edition=request.edition,
            expires_at=request.expires_on,
            max_chambers=request.max_chambers,
            features=request.features,
        )
    except (TypeError, ValueError) as err:
        raise LicenceAdminError(f"Licence non créée : {err}") from err
    # The licence must read back exactly as the application will read it.
    try:
        info = parse_and_validate_license(
            licence_key, target_machine_id=request.machine_id, public_key_b64=raw_public
        )
    except LicenseValidationError as err:
        raise LicenceAdminError(f"Contrôle de la licence créée échoué : {err}") from err
    record = {
        "issued_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "license_id": info.license_id,
        "customer_name": request.customer_name,
        "company_name": request.company_name,
        "machine_id": request.machine_id,
        "edition": request.edition,
        "expires_on": request.expires_on,
        "max_chambers": request.max_chambers,
        "features": ", ".join(request.features),
        "licence_key": licence_key,
    }
    return IssuedLicence(licence_key=licence_key, record=record)


def check_licence(licence_text: str, machine_id: str) -> str:
    """Says whether the application would accept this licence on this machine, and why not."""
    try:
        machine = normalise_machine_id(machine_id)
    except LicenceAdminError as err:
        return str(err)
    if not licence_text.strip():
        return "Collez la clé de licence."
    try:
        info = parse_and_validate_license(licence_text.strip(), target_machine_id=machine)
    except LicenseValidationError as err:
        return f"Refusée par l'application : {err}"
    except Exception as err:  # malformed text must never crash the dashboard
        return f"Refusée : texte illisible ({err.__class__.__name__})."
    return (
        f"Acceptée : {info.company_name}, édition {info.edition}, "
        f"expire le {info.expires_at:%Y-%m-%d}, {info.max_chambers} chambres."
    )


# --- History ------------------------------------------------------------------

def load_history(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        raise LicenceAdminError(f"Historique illisible ({path.name}) : {err}") from err
    if not isinstance(data, list):
        raise LicenceAdminError(f"Historique invalide ({path.name}).")
    return data


def append_history(path: Path, record: Dict[str, object]) -> None:
    records = load_history(path)
    records.append(record)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, path)
    except OSError as err:
        raise LicenceAdminError(f"Impossible d'enregistrer l'historique : {err}") from err


def find_licences_for_machine(records: List[Dict[str, object]], machine_id: str) -> List[Dict[str, object]]:
    return [record for record in records if record.get("machine_id") == machine_id]


def export_csv(path: Path, records: List[Dict[str, object]]) -> None:
    # utf-8-sig so that Excel opens the French and Arabic names correctly. Keys are not exported.
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
