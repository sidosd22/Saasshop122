"""Invoices use one language throughout: labels, statuses, amounts and the texts written at creation."""
import re
from decimal import Decimal

import pytest

from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.chamber import Chamber
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.models.product import Product
from frigo_gestion_pro.app.reports.pdf_generator import (
    _STATUS_LABELS,
    PDFReportGenerator,
    _doc_labels,
    _payment_method_label,
    _pdf_money,
    _pdf_number,
    _status_label,
)
from frigo_gestion_pro.app.security import session as auth_session
from frigo_gestion_pro.app.services.invoice_service import InvoiceService, _day_word, _plain_number
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.services.storage_service import StorageService
from frigo_gestion_pro.app.utils.helpers import currency_symbol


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


def _plain(text):
    # Narrow and non-breaking spaces are valid thousands separators in formatted amounts.
    return text.replace(" ", " ").replace(" ", " ")


def _sample_invoice(lang):
    return {
        "invoice_number": "FACT-TEST-0001",
        "issue_date": "2026-12-10",
        "due_date": None,
        "status": "UNPAID",
        "customer": {
            "name": "زبون تجريبي" if lang == "ar" else "Client Test",
            "company": "",
            "address": "",
            "tax_identifier": "",
        },
        "items": [{"description": "Stockage Poulet", "quantity": 2, "unit_price": 2500, "total_price": 5000}],
        "subtotal": 5000,
        "tax_rate": 19,
        "tax_amount": 950,
        "total_amount": 5950,
        "paid_amount": 0,
        "remaining_balance": 5950,
        "language": lang,
    }


def _seed_storage(db, product_name):
    with db.session_scope() as session:
        customer = Customer(name="Client Test")
        chamber = Chamber(name="Chambre Test", code="AT-01", capacity_kg=5000, capacity_boxes=100)
        product = Product(
            name=product_name,
            category="Food",
            default_storage_price=Decimal("5.00"),
            default_unit_price=Decimal("5.00"),
        )
        session.add_all([customer, chamber, product])
        session.flush()
        return customer.id, chamber.id, product.id


def _exit_shipment(db, product_name):
    customer_id, chamber_id, product_id = _seed_storage(db, product_name)
    storage = StorageService(db)
    entry = storage.create_entry_shipment(
        customer_id,
        [{"product_id": product_id, "chamber_id": chamber_id, "weight_kg": 100, "box_count": 2, "unit_price": 5}],
    )
    return storage.create_exit_shipment(
        customer_id,
        [{"batch_id": entry.items[0].batch_id, "weight_kg": 100, "box_count": 2}],
    )


# --- Labels, statuses, amounts ------------------------------------------------------

def test_invoice_labels_have_the_same_keys_in_every_language():
    assert set(_doc_labels("ar")) == set(_doc_labels("fr")) == set(_doc_labels("en"))


def test_statuses_are_translated_for_each_document_language():
    assert set(_STATUS_LABELS["ar"]) == set(_STATUS_LABELS["fr"]) == set(_STATUS_LABELS["en"])
    assert _status_label("UNPAID", "fr") == "Impayée"
    assert _status_label("UNPAID", "ar") == "غير مدفوعة"
    assert _status_label("UNPAID", "en") == "Unpaid"


def test_amounts_follow_the_document_language():
    french = _plain(_pdf_money(11900, "fr"))
    assert "11 900,00" in french and "DA" in french

    arabic = _pdf_money(11900, "ar")
    assert "11,900.00" in arabic and "د.ج" in arabic
    assert "\u2066" not in arabic

    english = _plain(_pdf_money(11900, "en"))
    assert "11,900.00" in english and "DZD" in english


def test_column_currency_matches_the_amounts_in_each_language():
    # The bon header and the amounts must name the same currency: "DA" in French, "د.ج" in Arabic.
    for lang in ("fr", "ar", "en"):
        assert currency_symbol(lang) in _pdf_money(1, lang)


def test_quantities_and_rates_follow_the_document_language():
    assert _pdf_number(2.5, "fr", 1) == "2,5"
    assert _pdf_number(1234.5, "fr") == "1 234,50"
    assert _pdf_number(1234.5, "ar") == "1,234.50"
    assert _pdf_number(1234.5, "en") == "1,234.50"


def test_payment_method_follows_the_document_language():
    assert _payment_method_label("ESPECES", "fr") == "Espèces"
    assert _payment_method_label("CASH", "ar") == "نقداً"
    assert _payment_method_label("TRANSFER", "en") == "Bank transfer"
    assert _payment_method_label("MYSTERY", "ar") == "MYSTERY"


# --- Texts written into an invoice at creation ----------------------------------------

def test_day_units_agree_with_the_number_of_days():
    assert _day_word(1, "fr") == "jour" and _day_word(12, "fr") == "jours"
    assert _day_word(1, "en") == "day" and _day_word(12, "en") == "days"
    assert [_day_word(n, "ar") for n in (1, 2, 5, 12)] == ["يوم", "يومان", "أيام", "يوماً"]


def test_descriptions_use_the_number_format_of_their_language():
    assert _plain_number(98, "fr") == "98,00"
    assert _plain_number(1234.5, "fr") == "1 234,50"
    assert _plain_number(1234.5, "en") == "1,234.50"


def test_storage_invoice_is_written_in_the_application_language(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'storage-ar.db'}")
    db.create_all_tables()
    try:
        SettingsService(db).set_active_language("ar")
        exit_doc = _exit_shipment(db, "دجاج مجمد")

        invoice = InvoiceService(db).create_invoice_from_exit_shipment(exit_doc.id)

        description = invoice.items[0].description
        assert description.startswith("تخزين دجاج مجمد - ")
        assert "كغ صافي" in description
        assert "د.ج" in description
        assert "Stockage" not in description and "kg" not in description
        assert invoice.notes.startswith("أُنشئت من بون الخروج رقم")
    finally:
        db.close()


def test_storage_invoice_is_written_in_french_by_default(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'storage-fr.db'}")
    db.create_all_tables()
    try:
        exit_doc = _exit_shipment(db, "Poulet")

        invoice = InvoiceService(db).create_invoice_from_exit_shipment(exit_doc.id)

        description = invoice.items[0].description
        assert description.startswith("Stockage Poulet - ")
        assert re.search(r"\d+,\d{2} kg net \(\d+ jours? @ \d+,\d{2} DA\)", description)
    finally:
        db.close()


def test_manual_invoice_default_description_follows_the_application_language(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'manual-ar.db'}")
    db.create_all_tables()
    try:
        SettingsService(db).set_active_language("ar")
        customer_id, _, _ = _seed_storage(db, "Poulet")
        service = InvoiceService(db)

        missing = service.create_invoice(customer_id, [{"quantity": 1, "unit_price": 100}])
        empty_none = service.create_invoice(customer_id, [{"description": None, "quantity": 1, "unit_price": 100}])

        assert missing.items[0].description == "خدمة تبريد 1"
        assert empty_none.items[0].description == "خدمة تبريد 1"
    finally:
        db.close()


# --- PDF documents in each language -------------------------------------------------

@pytest.mark.parametrize("language", ["fr", "ar", "en"])
def test_invoice_pdf_renders_in_each_language(tmp_path, language):
    out = tmp_path / f"invoice_{language}.pdf"
    company = {
        "company_name": "Test SARL",
        "company_phone": "0550000000",
        "company_address": "Zone Industrielle",
        "company_rc": "16/00-1234567",
        "company_nif": "000000000000000",
    }

    PDFReportGenerator().generate_invoice_pdf(_sample_invoice(language), company, str(out))

    assert out.stat().st_size > 1000


@pytest.mark.parametrize("language", ["fr", "ar", "en"])
def test_payment_receipt_renders_in_each_language(tmp_path, language):
    out = tmp_path / f"receipt_{language}.pdf"
    payment = {
        "payment_number": "REC-2026-00001",
        "payment_date": "10/12/2026",
        "amount": Decimal("5950.00"),
        "payment_method": "ESPECES",
        "customer": {"name": "Client Test"},
        "language": language,
    }

    PDFReportGenerator().generate_payment_receipt_pdf(payment, {"company_name": "Test SARL"}, str(out))

    assert out.stat().st_size > 1000
