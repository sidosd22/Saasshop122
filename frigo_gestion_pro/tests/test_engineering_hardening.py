import base64
from datetime import datetime, timezone, timedelta
from decimal import Decimal

import pytest
from cryptography.hazmat.primitives.asymmetric import ed25519

from frigo_gestion_pro.app.business.freinte_calculator import FreinteCalculator
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.licensing.crypto import sign_license_payload, generate_ed25519_keypair
from frigo_gestion_pro.app.licensing.validator import parse_and_validate_license, LicenseValidationError
from frigo_gestion_pro.app.security.hasher import hash_password, verify_password


def test_database_foreign_keys_and_schema(tmp_path):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'test.db'}")
    db.create_all_tables()
    with db.engine.connect() as conn:
        assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    db.close()


def test_freinte_decimal_and_bounds():
    result = FreinteCalculator.calculate(Decimal("100.00"), Decimal("2.00"))
    assert result.freinte_weight_kg == Decimal("2.00")
    assert result.net_weight_kg == Decimal("98.00")
    with pytest.raises(ValueError):
        FreinteCalculator.calculate(Decimal("100"), Decimal("100.01"))
    with pytest.raises(ValueError):
        FreinteCalculator.calculate(Decimal("-1"), Decimal("2"))


def test_password_hash_and_wrong_password():
    hashed = hash_password("StrongPass123!")
    assert verify_password("StrongPass123!", hashed)
    assert not verify_password("wrong", hashed)


def test_license_signature_and_machine_binding():
    private, public = generate_ed25519_keypair()
    now = datetime.now(timezone.utc)
    payload = {
        "license_id": "LIC-TEST-001",
        "customer_name": "Test",
        "company_name": "Test SARL",
        "edition": "COMMERCIAL",
        "issued_at": (now - timedelta(minutes=1)).isoformat(),
        "expires_at": (now + timedelta(days=30)).isoformat(),
        "machine_id": "ABC123",
        "max_chambers": 20,
        "features": ["STORAGE", "INVOICING"],
    }
    signature = sign_license_payload(payload, private)
    bundle = base64.b64encode((__import__('json').dumps({"payload": payload, "signature": signature})).encode()).decode()
    info = parse_and_validate_license(bundle, target_machine_id="ABC123", public_key_b64=public)
    assert info.is_valid and info.machine_id == "ABC123"
    with pytest.raises(LicenseValidationError):
        parse_and_validate_license(bundle, target_machine_id="OTHER", public_key_b64=public)


def test_license_rejects_tampering():
    private, public = generate_ed25519_keypair()
    now = datetime.now(timezone.utc)
    payload = {
        "license_id": "LIC-TEST-002", "customer_name": "A", "company_name": "B",
        "edition": "COMMERCIAL", "issued_at": now.isoformat(),
        "expires_at": (now + timedelta(days=1)).isoformat(), "machine_id": "ABC",
        "features": ["STORAGE"], "max_chambers": 20,
    }
    sig = sign_license_payload(payload, private)
    payload["company_name"] = "TAMPERED"
    with pytest.raises(LicenseValidationError):
        parse_and_validate_license(__import__('json').dumps({"payload": payload, "signature": sig}), "ABC", public)


def test_embedded_public_key_representations_match():
    from frigo_gestion_pro.app.licensing.crypto import VENDOR_PUBLIC_KEY_B64, VENDOR_PUBLIC_KEY_RAW_B64
    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.hazmat.primitives import serialization
    der = base64.b64decode(VENDOR_PUBLIC_KEY_B64, validate=True)
    raw = base64.b64decode(VENDOR_PUBLIC_KEY_RAW_B64, validate=True)
    key = serialization.load_der_public_key(der)
    assert isinstance(key, ed25519.Ed25519PublicKey)
    assert key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw) == raw
