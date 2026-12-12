"""
Asymmetric Cryptography for License Signing and Verification
Uses Ed25519 digital signatures.
The application contains ONLY the PUBLIC KEY.
"""
import base64
import json
from typing import Any, Dict, Tuple

try:
    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.exceptions import InvalidSignature
    _HAS_CRYPTO = True
except ImportError:
    _HAS_CRYPTO = False


# Vendor Master Public Key embedded in the application (Base64 encoded Ed25519 public key)
# The corresponding PRIVATE KEY is NEVER bundled inside the app; it exists only in the vendor keygen script.
VENDOR_PUBLIC_KEY_B64 = "MCowBQYDK2VwAyEAPaOR28a5axKwKm50TI7bMmo4MjXF4vD/T/wVnEjs/gQ="
# Raw 32-byte public key representation for fallback/direct Ed25519
VENDOR_PUBLIC_KEY_RAW_B64 = "PaOR28a5axKwKm50TI7bMmo4MjXF4vD/T/wVnEjs/gQ="


def canonical_json(data: Dict[str, Any]) -> bytes:
    """Serializes dictionary to deterministic canonical JSON bytes."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def generate_ed25519_keypair() -> Tuple[str, str]:
    """Generates a raw base64 Ed25519 private/public keypair (for vendor keygen/testing)."""
    if not _HAS_CRYPTO:
        raise RuntimeError("The 'cryptography' library is required.")
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    from cryptography.hazmat.primitives import serialization
    priv_bytes = priv.private_bytes_raw()
    pub_bytes = pub.public_bytes_raw()
    return base64.b64encode(priv_bytes).decode("utf-8"), base64.b64encode(pub_bytes).decode("utf-8")


def sign_license_payload(
    payload: Dict[str, Any], private_key_b64: str
) -> str:
    """Signs payload dictionary with private key, returns base64 signature string."""
    if not _HAS_CRYPTO:
        raise RuntimeError("The 'cryptography' library is required.")
    priv_bytes = base64.b64decode(private_key_b64)
    priv = ed25519.Ed25519PrivateKey.from_private_bytes(priv_bytes)
    data_bytes = canonical_json(payload)
    sig = priv.sign(data_bytes)
    return base64.b64encode(sig).decode("utf-8")


def verify_license_signature(
    payload: Dict[str, Any], signature_b64: str, public_key_b64: str = VENDOR_PUBLIC_KEY_RAW_B64
) -> bool:
    """
    Verifies the cryptographic Ed25519 digital signature of a license payload.
    """
    if not _HAS_CRYPTO:
        raise RuntimeError("The 'cryptography' library is required for license validation.")

    try:
        raw_sig = base64.b64decode(signature_b64, validate=True)
        raw_pub = base64.b64decode(public_key_b64, validate=True)
        if len(raw_sig) != 64 or len(raw_pub) != 32:
            return False
        public_key = ed25519.Ed25519PublicKey.from_public_bytes(raw_pub)
        public_key.verify(raw_sig, canonical_json(payload))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False
    except Exception:
        # Verification is deliberately fail-closed. Never let malformed
        # license material crash the application bootstrap.
        return False
