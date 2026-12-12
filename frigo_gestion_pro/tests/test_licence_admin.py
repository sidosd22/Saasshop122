"""Vendor licence dashboard: keys, issuing, history, and the same checks the application applies."""

import base64
import csv
import os

import pytest

from frigo_gestion_pro.app.licensing import crypto as app_crypto
from frigo_gestion_pro.app.licensing import validator
from frigo_gestion_pro.app.licensing.validator import LicenseValidationError, parse_and_validate_license
from frigo_gestion_pro.licence_admin import licence_issuer as core

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

MACHINE = "FGP-A8F2-73C1-9B44-E012"


def _new_key(tmp_path, name="cle.txt"):
    return core.create_key_pair(tmp_path / name)


def _accept_key_in_app(monkeypatch, public_raw):
    # Makes the application use this public key, both in the check and in the validator.
    monkeypatch.setattr(app_crypto, "VENDOR_PUBLIC_KEY_RAW_B64", public_raw)
    monkeypatch.setattr(validator, "VENDOR_PUBLIC_KEY_RAW_B64", public_raw)


def test_private_key_is_read_from_raw_base64_and_from_pem(tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519

    private_raw, _raw_public, _der = _new_key(tmp_path)
    assert core.read_private_key_text(private_raw + "\n") == private_raw
    pem = ed25519.Ed25519PrivateKey.from_private_bytes(base64.b64decode(private_raw)).private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode("ascii")
    assert core.read_private_key_text(pem) == private_raw
    with pytest.raises(core.LicenceAdminError):
        core.read_private_key_text("ABCD")  # decodes to 3 bytes, not 32


def test_public_key_der_has_the_format_used_in_crypto_py(tmp_path):
    private_raw, raw_public, der_public = _new_key(tmp_path)
    assert der_public.startswith("MCowBQYDK2VwAyEA")  # Ed25519 SubjectPublicKeyInfo header
    assert base64.b64decode(der_public)[-32:] == base64.b64decode(raw_public)
    assert core.public_keys_for(private_raw) == (raw_public, der_public)


def test_key_is_only_accepted_when_the_application_holds_its_public_key(tmp_path, monkeypatch):
    private_raw, raw_public, _der = _new_key(tmp_path)
    assert core.matches_application(private_raw) is False  # the application still has the shipped key
    _accept_key_in_app(monkeypatch, raw_public)
    assert core.matches_application(private_raw) is True


def test_create_key_pair_never_overwrites_an_existing_file(tmp_path):
    _new_key(tmp_path)
    with pytest.raises(core.LicenceAdminError):
        _new_key(tmp_path)


def test_key_location_is_remembered_outside_the_project(tmp_path):
    key = tmp_path / "cle.txt"
    core.write_key_path(tmp_path / "home", key)
    assert core.read_key_path(tmp_path / "home") == key
    assert core.read_key_path(tmp_path / "vide") is None


def test_issued_licence_is_accepted_by_the_application_for_that_machine_only(tmp_path, monkeypatch):
    private_raw, raw_public, _der = _new_key(tmp_path)
    _accept_key_in_app(monkeypatch, raw_public)
    request = core.LicenceRequest("Ali Benali", "Frigo Test SARL", MACHINE.lower())
    issued = core.issue_licence(private_raw, request)
    info = parse_and_validate_license(issued.licence_key, target_machine_id=MACHINE)
    assert info.company_name == "Frigo Test SARL"
    assert info.edition == core.DEFAULT_EDITION
    assert issued.record["machine_id"] == MACHINE
    with pytest.raises(LicenseValidationError):
        parse_and_validate_license(issued.licence_key, target_machine_id="FGP-0000-0000-0000-0000")
    assert core.check_licence(issued.licence_key, "FGP-0000-0000-0000-0000").startswith("Refusée")
    assert core.check_licence(issued.licence_key, MACHINE).startswith("Acceptée")


def test_a_licence_signed_with_another_key_is_refused(tmp_path, monkeypatch):
    private_raw, _raw_public, _der = _new_key(tmp_path)
    _other_raw, other_public, _other_der = _new_key(tmp_path, "autre.txt")
    _accept_key_in_app(monkeypatch, other_public)
    issued = core.issue_licence(private_raw, core.LicenceRequest("Ali", "Société", MACHINE))
    assert core.check_licence(issued.licence_key, MACHINE).startswith("Refusée")


def test_request_is_checked_before_any_licence_is_signed():
    base = dict(customer_name="Ali", company_name="Société", machine_id=MACHINE)
    with pytest.raises(core.LicenceAdminError):
        core.LicenceRequest(**{**base, "machine_id": "FGP-12"}).checked()
    with pytest.raises(core.LicenceAdminError):
        core.LicenceRequest(**{**base, "company_name": "  "}).checked()
    with pytest.raises(core.LicenceAdminError):
        core.LicenceRequest(**{**base, "expires_on": "2000-01-01"}).checked()
    with pytest.raises(core.LicenceAdminError):
        core.LicenceRequest(**{**base, "features": []}).checked()


def test_history_keeps_every_licence_and_finds_earlier_ones_for_a_machine(tmp_path, monkeypatch):
    private_raw, raw_public, _der = _new_key(tmp_path)
    _accept_key_in_app(monkeypatch, raw_public)
    history = tmp_path / "licences_emises.json"
    for company in ("Société A", "Société B"):
        issued = core.issue_licence(private_raw, core.LicenceRequest("Client", company, MACHINE))
        core.append_history(history, issued.record)
    records = core.load_history(history)
    assert [record["company_name"] for record in records] == ["Société A", "Société B"]
    assert len(core.find_licences_for_machine(records, MACHINE)) == 2
    export = tmp_path / "export.csv"
    core.export_csv(export, records)
    with export.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2
    assert rows[0]["company_name"] == "Société A"
    assert "licence_key" not in rows[0]


def test_dashboard_issues_a_licence_the_application_accepts(tmp_path, monkeypatch):
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

    from frigo_gestion_pro.licence_admin import licence_dashboard as dashboard

    app = QApplication.instance() or QApplication([])
    private_raw, raw_public, _der = _new_key(tmp_path)
    _accept_key_in_app(monkeypatch, raw_public)
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args, **kwargs: (str(tmp_path / "cle.txt"), ""))

    window = dashboard.LicenceDashboard(home=tmp_path / "home")
    try:
        window._choose_key()
        assert window.private_raw == private_raw
        window.customer_edit.setText("Ali Benali")
        window.company_edit.setText("Frigo Test SARL")
        window.machine_edit.setText("fgp-a8f2-73c1-9b44-e012")
        window._generate()
        assert warnings == []
        info = parse_and_validate_license(window.output.toPlainText(), target_machine_id=MACHINE)
        assert info.company_name == "Frigo Test SARL"
        assert len(window.records) == 1
        assert window.table.rowCount() == 1
    finally:
        window.close()
    assert app is not None


def test_dashboard_refuses_to_sign_with_a_key_the_application_does_not_hold(tmp_path, monkeypatch):
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication, QMessageBox

    from frigo_gestion_pro.licence_admin import licence_dashboard as dashboard

    app = QApplication.instance() or QApplication([])
    private_raw, _raw_public, _der = _new_key(tmp_path)
    _other_raw, other_public, _other_der = _new_key(tmp_path, "autre.txt")
    _accept_key_in_app(monkeypatch, other_public)
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args))

    window = dashboard.LicenceDashboard(home=tmp_path / "home")
    try:
        window.private_raw = private_raw
        window.customer_edit.setText("Ali")
        window.company_edit.setText("Société")
        window.machine_edit.setText(MACHINE)
        window._generate()
        assert len(warnings) == 1
        assert window.output.toPlainText() == ""
        assert window.records == []
    finally:
        window.close()
    assert app is not None
