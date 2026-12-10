"""Regression tests for the adversarial QA pass (sequences, billing, restore, logging, host probes)."""
import logging
import sqlite3
from datetime import date
from decimal import Decimal

import pytest

from frigo_gestion_pro.app.business.invoice_generator import SequenceGenerator, _next_sequence
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.chamber import Chamber
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.models.invoice import InvoiceStatus
from frigo_gestion_pro.app.models.product import Product
from frigo_gestion_pro.app.models.storage import StorageBatch
from frigo_gestion_pro.app.security import session as auth_session
from frigo_gestion_pro.app.security.hardware import _windows_tool
from frigo_gestion_pro.app.security.validator import ValidationError
from frigo_gestion_pro.app.services.backup_service import BackupService
from frigo_gestion_pro.app.services.invoice_service import InvoiceService
from frigo_gestion_pro.app.services.storage_service import StorageService
from frigo_gestion_pro.app.utils.logger import SensitiveDataFilter


@pytest.fixture
def owner_context():
    owner = type(
        "Owner",
        (),
        {"username": "qa-owner", "is_owner": True, "has_permission": lambda self, permission: True},
    )()
    auth_session.set_current_user(owner)
    try:
        yield
    finally:
        auth_session.clear_current_user()


class _FakeResult:
    def __init__(self, values):
        self._values = values

    def scalars(self):
        return iter(self._values)

    def all(self):
        return list(self._values)


class _FakeSession:
    def __init__(self, values=None, error=None):
        self._values = values or []
        self._error = error

    def execute(self, _stmt):
        if self._error is not None:
            raise self._error
        return _FakeResult(self._values)


def _seed_inventory(db, *, box_capacity=100):
    with db.session_scope() as session:
        customer = Customer(name="Customer Attack")
        chamber = Chamber(name="Chamber Attack", code="AT-01", capacity_kg=5000, capacity_boxes=box_capacity)
        product = Product(
            name="Attack Product",
            category="Food",
            default_storage_price=Decimal("10.00"),
            default_unit_price=Decimal("10.00"),
        )
        session.add_all([customer, chamber, product])
        session.flush()
        return customer.id, chamber.id, product.id


# --- Sequence numbering -------------------------------------------------------

def test_next_number_uses_highest_numeric_suffix_not_lexical_order():
    # Lexically "LOT-…-9999" sorts after "LOT-…-10000", which used to make the
    # counter restart or jump. The next number must follow the numeric maximum.
    session = _FakeSession(["LOT-20260101-0002", "LOT-20260101-9999", "LOT-20260101-10000"])
    result = _next_sequence(session, StorageBatch.batch_number, "LOT-20260101-", 4)
    assert result == "LOT-20260101-10001"


def test_next_number_ignores_foreign_or_non_numeric_suffixes():
    session = _FakeSession(["FACT-2026-000003", "FACT-2026-ABC", "FACT-2026-"])
    assert _next_sequence(session, StorageBatch.batch_number, "FACT-2026-", 6) == "FACT-2026-000004"


def test_sequence_never_falls_back_to_timestamp_when_database_fails():
    failing = _FakeSession(error=RuntimeError("database is locked"))
    with pytest.raises(RuntimeError, match="database is locked"):
        SequenceGenerator.generate_invoice_number(failing, year=2026, prefix_template="FACT-DZ-{YEAR}-")


def test_sequence_requires_a_session():
    with pytest.raises(ValueError, match="session is required"):
        SequenceGenerator.generate_payment_number(None)
    with pytest.raises(ValueError, match="session is required"):
        SequenceGenerator.generate_batch_number()


# --- Billing --------------------------------------------------------------------

def test_cancelled_invoice_releases_exit_shipment_for_reinvoicing(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'reinvoice.db'}")
    db.create_all_tables()
    try:
        customer_id, chamber_id, product_id = _seed_inventory(db)
        storage = StorageService(db)
        entry = storage.create_entry_shipment(
            customer_id,
            [{"product_id": product_id, "chamber_id": chamber_id, "weight_kg": 100, "box_count": 2, "unit_price": 5}],
        )
        exit_doc = storage.create_exit_shipment(
            customer_id,
            [{"batch_id": entry.items[0].batch_id, "weight_kg": 100, "box_count": 2}],
        )
        invoices = InvoiceService(db)
        first = invoices.create_invoice_from_exit_shipment(exit_doc.id)
        assert invoices.cancel_invoice(first.id) is True

        second = invoices.create_invoice_from_exit_shipment(exit_doc.id)

        assert second.id != first.id
        assert second.status != InvoiceStatus.CANCELLED.value
        assert second.source_shipment_id == exit_doc.id
        cancelled = invoices.get_invoice_by_id(first.id)
        assert cancelled.status == InvoiceStatus.CANCELLED.value
        assert cancelled.source_shipment_id is None
    finally:
        db.close()


def test_two_lines_for_same_fixed_batch_in_one_exit_are_charged_once(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'split-lines.db'}")
    db.create_all_tables()
    try:
        customer_id, chamber_id, product_id = _seed_inventory(db)
        storage = StorageService(db)
        entry = storage.create_entry_shipment(
            customer_id,
            [{
                "product_id": product_id,
                "chamber_id": chamber_id,
                "weight_kg": 1000,
                "box_count": 0,
                "unit_price": 100,
                "pricing_unit": "FIXED_BATCH",
                "freinte_percentage": 0,
            }],
        )
        batch_id = entry.items[0].batch_id

        # Splitting one withdrawal into several lines in the same request must
        # not multiply the one-time fixed charge.
        exit_doc = storage.create_exit_shipment(
            customer_id,
            [
                {"batch_id": batch_id, "weight_kg": 300},
                {"batch_id": batch_id, "weight_kg": 300},
            ],
        )

        assert [item.line_total for item in exit_doc.items] == [Decimal("100.00"), Decimal("0.00")]
        assert exit_doc.calculated_fee == Decimal("100.00")
    finally:
        db.close()


# --- Backup restore -------------------------------------------------------------

def test_restore_rejects_sqlite_file_that_is_not_a_frigo_database(tmp_path, owner_context):
    foreign = tmp_path / "foreign.db"
    with sqlite3.connect(str(foreign)) as conn:
        conn.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT)")
    service = BackupService(DatabaseManager(f"sqlite:///{tmp_path / 'live.db'}"))
    with pytest.raises(ValueError, match="not a Frigo Manager database"):
        service.restore_backup(foreign)


def test_restore_rejects_non_database_file(tmp_path, owner_context):
    garbage = tmp_path / "garbage.db"
    garbage.write_bytes(b"this is not sqlite" * 100)
    service = BackupService(DatabaseManager(f"sqlite:///{tmp_path / 'live2.db'}"))
    with pytest.raises(ValueError):
        service.restore_backup(garbage)


# --- Logging ------------------------------------------------------------------------

def _record(msg, *args):
    return logging.LogRecord("frigo_gestion_pro", logging.INFO, __file__, 1, msg, args, None)


def test_log_filter_redacts_secrets_passed_as_arguments():
    record = _record("Connecting with token=%s", "abc123")
    SensitiveDataFilter().filter(record)
    assert record.getMessage() == "[REDACTED SENSITIVE LOG DATA]"


def test_log_filter_keeps_ordinary_messages_readable():
    for message in ("Invalid password for user: bob", "Login successful for alice", "Backup created"):
        record = _record(message)
        SensitiveDataFilter().filter(record)
        assert record.getMessage() == message


# --- Windows host probes ------------------------------------------------------------

def test_windows_hardware_probes_use_system32_not_path_lookup(monkeypatch):
    monkeypatch.setenv("SystemRoot", r"D:\Windows")
    wmic = _windows_tool("wmic.exe")
    ps = _windows_tool("powershell.exe")
    assert wmic == r"D:\Windows\System32\wbem\wmic.exe"
    assert ps == r"D:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"


# --- Account and settings authorization -----------------------------------------------

def _fake_operator(user_id, *, permissions=(), superuser=False, username="op"):
    class _Operator:
        pass

    op = _Operator()
    op.id = user_id
    op.username = username
    op.is_superuser = superuser
    op.is_active = True
    granted = {str(p) for p in permissions}
    op.has_permission = lambda code: getattr(code, "value", code) in granted
    return op


def test_settings_writes_are_gated_but_language_preference_stays_open(tmp_path):
    from frigo_gestion_pro.app.security.permissions import PermissionDeniedError
    from frigo_gestion_pro.app.services.settings_service import SettingsService

    db = DatabaseManager(f"sqlite:///{tmp_path / 'settings-gate.db'}")
    db.create_all_tables()
    try:
        settings = SettingsService(db)
        employee = _fake_operator(7, permissions=("settings.view",), username="emp")
        auth_session.set_current_user(employee)
        try:
            with pytest.raises(PermissionDeniedError):
                settings.save_setting("company_name", "Hacked Ltd", category="COMPANY")
            with pytest.raises(PermissionDeniedError):
                settings.set_country("FR")
            # Any role may change its interface language.
            settings.set_active_language("ar")
            assert settings.get_active_language() == "ar"
        finally:
            auth_session.clear_current_user()
    finally:
        db.close()


def test_self_password_change_always_requires_current_password_even_for_owner(tmp_path):
    from frigo_gestion_pro.app.services.auth_service import AuthService

    db = DatabaseManager(f"sqlite:///{tmp_path / 'pwd.db'}")
    db.create_all_tables()
    try:
        auth = AuthService(db)
        auth.sync_permission_catalog()
        owner = auth.register_initial_owner("owner1", "secret123", "Owner One")
        session_owner = auth.authenticate("owner1", "secret123")
        assert session_owner is not None
        try:
            with pytest.raises(ValidationError):
                auth.change_password(user_id=owner.id, new_password="newsecret123")
            assert auth.change_password(
                user_id=owner.id, old_password="secret123", new_password="newsecret123"
            ) is True
        finally:
            auth_session.clear_current_user()
    finally:
        db.close()


def test_manager_cannot_reset_superuser_password(tmp_path):
    from frigo_gestion_pro.app.security.permissions import PermissionDeniedError
    from frigo_gestion_pro.app.services.auth_service import AuthService

    db = DatabaseManager(f"sqlite:///{tmp_path / 'reset.db'}")
    db.create_all_tables()
    try:
        auth = AuthService(db)
        auth.sync_permission_catalog()
        owner = auth.register_initial_owner("owner2", "secret123", "Owner Two")
        manager = _fake_operator(42, permissions=("employees.manage",), superuser=False, username="mgr")
        auth_session.set_current_user(manager)
        try:
            with pytest.raises(PermissionDeniedError, match="superuser"):
                auth.change_password(user_id=owner.id, new_password="hijack1234")
        finally:
            auth_session.clear_current_user()
    finally:
        db.close()


def test_forged_operator_object_cannot_reset_passwords_without_a_session(tmp_path):
    from frigo_gestion_pro.app.security.permissions import PermissionDeniedError
    from frigo_gestion_pro.app.services.auth_service import AuthService

    db = DatabaseManager(f"sqlite:///{tmp_path / 'forged.db'}")
    db.create_all_tables()
    try:
        auth = AuthService(db)
        auth.sync_permission_catalog()
        owner = auth.register_initial_owner("owner3", "secret123", "Owner Three")
        forged = _fake_operator(999, permissions=("employees.manage",), superuser=True, username="forged")
        auth_session.clear_current_user()
        with pytest.raises(PermissionDeniedError):
            auth.change_password(user_id=owner.id, new_password="takeover123", operator_user=forged)
        with pytest.raises(PermissionDeniedError):
            auth.deactivate_user(owner.id, operator_user=forged)
        # The owner's credentials still work: nothing was changed.
        assert auth.authenticate("owner3", "secret123") is not None
    finally:
        auth_session.clear_current_user()
        db.close()


# --- Cold-chain evidence, payroll and record retention -------------------------------

def _owner_ctx():
    owner = type(
        "Owner",
        (),
        {"username": "record-owner", "id": 1, "is_superuser": True, "has_permission": lambda self, p: True},
    )()
    auth_session.set_current_user(owner)
    return owner


def test_temperature_readings_reject_future_timestamps_and_non_finite_values(tmp_path):
    from datetime import timedelta
    from frigo_gestion_pro.app.database.base import utcnow_naive
    from frigo_gestion_pro.app.services.temperature_service import TemperatureService

    db = DatabaseManager(f"sqlite:///{tmp_path / 'haccp.db'}")
    db.create_all_tables()
    _owner_ctx()
    try:
        with db.session_scope() as session:
            chamber = Chamber(name="HACCP", code="HC-01", capacity_kg=1000, capacity_boxes=0,
                              temperature_min=-25, temperature_max=-18)
            session.add(chamber)
            session.flush()
            chamber_id = chamber.id
        service = TemperatureService(db)
        with pytest.raises(ValidationError, match="future"):
            service.record_temperature(chamber_id, -20, timestamp=utcnow_naive() + timedelta(days=2))
        with pytest.raises(ValidationError):
            service.record_temperature(chamber_id, float("nan"))
        with pytest.raises(ValidationError):
            service.record_temperature(chamber_id, -20, humidity_percentage=150)
        log = service.record_temperature(chamber_id, -20, operator_username="someone-else")
        assert log.recorded_by == "record-owner"
    finally:
        auth_session.clear_current_user()
        db.close()


def test_employee_with_payroll_history_cannot_be_deleted(tmp_path):
    from frigo_gestion_pro.app.services.employee_service import EmployeeService
    from frigo_gestion_pro.app.security.validator import ValidationError as VE

    db = DatabaseManager(f"sqlite:///{tmp_path / 'payroll.db'}")
    db.create_all_tables()
    _owner_ctx()
    try:
        service = EmployeeService(db)
        emp = service.create_employee("Ali", "Benali", "Chauffeur", base_salary=50000)
        service.record_salary_or_advance(emp.id, 20000)
        with pytest.raises(VE, match="payroll history"):
            service.delete_employee(emp.id)
    finally:
        auth_session.clear_current_user()
        db.close()


def test_chamber_and_customer_with_records_cannot_be_deleted(tmp_path):
    from frigo_gestion_pro.app.models.temperature import TemperatureLog
    from frigo_gestion_pro.app.models.payment import Payment, PaymentMethod
    from frigo_gestion_pro.app.services.chamber_service import ChamberService
    from frigo_gestion_pro.app.services.customer_service import CustomerService

    db = DatabaseManager(f"sqlite:///{tmp_path / 'retention.db'}")
    db.create_all_tables()
    _owner_ctx()
    try:
        with db.session_scope() as session:
            chamber = Chamber(name="Logged", code="LG-01", capacity_kg=1000, capacity_boxes=0)
            customer = Customer(name="Paid Customer")
            session.add_all([chamber, customer])
            session.flush()
            session.add(TemperatureLog(chamber_id=chamber.id, temperature=Decimal("-20")))
            session.add(Payment(
                payment_number="REC-TEST-00001", customer_id=customer.id, payment_date=date.today(),
                amount=Decimal("10.00"), payment_method="ESPECES", created_by=None,
            ))
            session.flush()
            chamber_id, customer_id = chamber.id, customer.id
        with pytest.raises(ValidationError, match="temperature history"):
            ChamberService(db).delete_chamber(chamber_id)
        with pytest.raises(ValidationError):
            CustomerService(db).delete_customer(customer_id)
    finally:
        auth_session.clear_current_user()
        db.close()


def test_message_box_copy_is_translated_for_arabic_and_english():
    from frigo_gestion_pro.app.i18n.translator import get_translator

    translator = get_translator()
    try:
        translator.set_language("ar")
        assert translator.translate_text("Veuillez choisir un client.") == "يرجى اختيار عميل."
        translator.set_language("en")
        assert translator.translate_text("Sécurité") == "Security"
    finally:
        translator.set_language("fr")


def test_salary_recovers_outstanding_advance_and_books_only_net_cash(tmp_path):
    from decimal import Decimal as D
    from frigo_gestion_pro.app.models.expense import Expense
    from frigo_gestion_pro.app.services.employee_service import EmployeeService

    db = DatabaseManager(f"sqlite:///{tmp_path / 'advance.db'}")
    db.create_all_tables()
    _owner_ctx()
    try:
        service = EmployeeService(db)
        emp = service.create_employee("Sara", "Haddad", "Technicienne", base_salary=50000)
        service.record_salary_or_advance(emp.id, 20000, is_advance=True)

        # Salary of 50 000 with a 20 000 advance outstanding: 30 000 is paid in cash.
        result = service.record_salary_or_advance(emp.id, 50000)
        assert result["advance_recovered"] == 20000.0
        assert result["remaining_debt"] == 0.0
        assert result["amount"] == 30000.0

        # Advance + net salary = the full salary cost, never more.
        with db.session_scope() as session:
            salary_costs = [
                e.amount for e in session.query(Expense).filter(Expense.category == "SALAIRES").all()
            ]
        assert sum(salary_costs, D("0")) == D("50000.00")
    finally:
        auth_session.clear_current_user()
        db.close()


def test_salary_smaller_than_debt_only_reduces_debt(tmp_path):
    from frigo_gestion_pro.app.services.employee_service import EmployeeService

    db = DatabaseManager(f"sqlite:///{tmp_path / 'advance2.db'}")
    db.create_all_tables()
    _owner_ctx()
    try:
        service = EmployeeService(db)
        emp = service.create_employee("Yacine", "Mansouri", "Chauffeur", base_salary=40000)
        service.record_salary_or_advance(emp.id, 20000, is_advance=True)
        result = service.record_salary_or_advance(emp.id, 10000)
        assert result["expense_number"] is None
        assert result["amount"] == 0.0
        assert result["remaining_debt"] == 10000.0
    finally:
        auth_session.clear_current_user()
        db.close()


def test_arabic_pdf_text_renders_without_libraqm(monkeypatch):
    # Windows wheels of Pillow may lack libraqm; the fallback must still render Arabic.
    from reportlab.lib.styles import ParagraphStyle
    from frigo_gestion_pro.app.reports import pdf_generator as pg

    from PIL import features

    style = ParagraphStyle("t", fontSize=10, leading=14)
    modes = [False]
    # The libraqm path can only run where Pillow was built with libraqm.
    if features.check("raqm"):
        modes.insert(0, True)
    for raqm in modes:
        monkeypatch.setattr(pg, "_raqm_available", lambda value=raqm: value)
        flowable = pg._arabic_flowable("مرحبا بكم في فرع الاختبار", style)
        assert flowable is not None


def test_invoice_pdf_fields_never_print_none_and_status_is_french():
    from frigo_gestion_pro.app.reports import pdf_generator as pg

    assert pg._or_dash(None) == "-"
    assert pg._or_dash("None") == "-"
    assert pg._or_dash("  ") == "-"
    assert pg._or_dash("Alger") == "Alger"
    assert pg._status_label("UNPAID") == "Impayée"
    assert pg._status_label("PAID") == "Payée"
    assert pg._status_label("UNKNOWN_X") == "UNKNOWN_X"


# --- Bidi control characters from copy-paste ---------------------------------------

def test_strip_bidi_controls_removes_isolates_and_embeddings():
    from frigo_gestion_pro.app.utils.text import strip_bidi_controls

    dirty = "\u2066بكم\u2069 \u202aabc\u202c \u2067x\u2068"
    assert strip_bidi_controls(dirty) == "بكم abc x"
    assert strip_bidi_controls(None) is None


def test_validated_text_never_keeps_bidi_controls():
    from frigo_gestion_pro.app.security.validator import validate_required_string

    assert validate_required_string("\u2066Client Test\u2069", "name", min_len=2) == "Client Test"


def test_arabic_pdf_text_with_isolates_does_not_crash(monkeypatch):
    # Regression: python-bidi raised "LRI not allowed here" on the no-libraqm path.
    from reportlab.lib.styles import ParagraphStyle
    from frigo_gestion_pro.app.reports import pdf_generator as pg

    monkeypatch.setattr(pg, "_raqm_available", lambda: False)
    style = ParagraphStyle("t", fontSize=10, leading=14)
    assert pg._arabic_flowable("ملاحظة \u2066بكم\u2069 نهاية", style) is not None
    assert pg._shape_arabic_for_basic_layout("مرحبا \u2066بكم\u2069") is not None


def test_pdf_paragraph_drops_bidi_isolates_before_drawing():
    from reportlab.lib.styles import ParagraphStyle
    from frigo_gestion_pro.app.reports import pdf_generator as pg

    style = ParagraphStyle("probe", fontSize=9)
    assert pg.Paragraph("Prestation \u2066test\u2069", style).getPlainText() == "Prestation test"


def test_company_header_omits_empty_contact_labels():
    from frigo_gestion_pro.app.reports import pdf_generator as pg

    contact = pg._join_parts("Zone Industrielle", pg._labelled("Tél", ""), pg._labelled("Email", None))
    assert pg._company_header("FRIGO", contact) == "<b>FRIGO</b><br/>Zone Industrielle"
    assert pg._join_parts(pg._labelled("RC", "123"), pg._labelled("NIF", "")) == "RC: 123"
    assert pg._labelled("Tél", "None") == ""


def test_invoice_item_description_is_stored_without_bidi_controls(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'bidi_items.db'}")
    db.create_all_tables()
    try:
        customer_id, _, _ = _seed_inventory(db)
        invoices = InvoiceService(db)
        invoice = invoices.create_invoice(
            customer_id,
            [{"description": "\u2066Prestation test\u2069", "quantity": 1, "unit_price": 10000}],
        )
        stored = invoices.get_invoice_by_id(invoice.id)
        assert [item.description for item in stored.items] == ["Prestation test"]
    finally:
        db.close()
