"""Delivery notes (bon d'entrée / bon de sortie) are printed in French, Arabic or English."""
import pytest

from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator, _bon_labels, _document_language


def _sample_entry(language):
    return {
        "shipment_number": "BE-TEST-0001",
        "customer_name": "Client Test",
        "shipment_date": "2026-12-10",
        "driver_name": "",
        "vehicle_plate": "00000-16-000",
        "total_weight_kg": 100.0,
        "total_box_count": 2,
        "language": language,
        "items": [
            {"batch_number": "LOT-1", "product_name": "Poulet", "chamber_code": "AT-01",
             "box_count": 2, "weight_kg": 100.0, "freinte_percentage": 1.5},
        ],
    }


def _sample_exit(language):
    return {
        "shipment_number": "BS-TEST-0001",
        "customer_name": "Client Test",
        "shipment_date": "2026-12-10",
        "driver_name": "Driver Test",
        "vehicle_plate": "00000-16-000",
        "duration_days": 12,
        "total_weight_kg": 100.0,
        "total_box_count": 2,
        "calculated_fee": 5000,
        "freinte_kg": 1.5,
        "net_weight_kg": 98.5,
        "language": language,
        "items": [
            {"batch_number": "LOT-1", "product_name": "Poulet", "box_count": 2, "weight_kg": 100.0,
             "freinte_weight_kg": 1.5, "net_weight_kg": 98.5, "line_total": 5000},
        ],
    }


def test_delivery_note_labels_have_the_same_keys_in_every_language():
    assert set(_bon_labels("ar")) == set(_bon_labels("fr")) == set(_bon_labels("en"))


def test_delivery_note_language_is_explicit_or_follows_the_application(monkeypatch):
    assert _document_language({"language": "en"}, {}) == "en"
    monkeypatch.setattr(get_translator(), "current_locale", "ar")
    assert _document_language({}, {}) == "ar"


@pytest.mark.parametrize("language", ["fr", "ar", "en"])
def test_delivery_notes_render_in_each_language(tmp_path, language):
    gen = PDFReportGenerator()
    profile = {"company_name": "Test SARL", "company_phone": "0550000000"}
    entry_path = tmp_path / f"entry_{language}.pdf"
    exit_path = tmp_path / f"exit_{language}.pdf"

    gen.generate_entry_receipt_pdf(_sample_entry(language), profile, str(entry_path))
    gen.generate_exit_receipt_pdf(_sample_exit(language), profile, str(exit_path))

    assert entry_path.stat().st_size > 1000
    assert exit_path.stat().st_size > 1000


def test_arabic_fallback_keeps_plates_dates_and_references_in_order():
    # Regression: without libraqm, python-bidi printed 00000-16-000 as 000-16-00000.
    from frigo_gestion_pro.app.reports.pdf_generator import _shape_arabic_for_basic_layout

    assert "00000-16-000" in _shape_arabic_for_basic_layout("رقم التسجيل: 00000-16-000")
    assert "2026-12-10" in _shape_arabic_for_basic_layout("تاريخ الدخول: 2026-12-10")
    assert "#BE-TEST-0001" in _shape_arabic_for_basic_layout("المرجع #BE-TEST-0001")


def test_arabic_line_that_starts_with_latin_text_keeps_rtl_order():
    # Regression: the company header printed "Zone Industrielle | هاتف: 0550000000" left to right
    # on builds without libraqm, because python-bidi guessed the direction from the first word.
    from frigo_gestion_pro.app.reports.pdf_generator import _shape_arabic_for_basic_layout

    shaped = _shape_arabic_for_basic_layout("Zone Industrielle | هاتف: 0550000000")
    assert shaped.startswith("0550000000")
    assert shaped.endswith("Zone Industrielle")


def test_latin_tokens_are_marked_for_raqm_without_changing_the_text():
    # Same protection as the basic engine, for builds where libraqm does the bidi work.
    from frigo_gestion_pro.app.reports.pdf_generator import _LRM, _prepare_arabic_for_raqm

    marked = _prepare_arabic_for_raqm("تاريخ الدخول: 2026-12-10\u2066")
    assert "\u2066" not in marked
    assert marked.replace(_LRM, "") == "تاريخ الدخول: 2026-12-10"
    assert marked.count(_LRM) == 2


def test_delivery_note_amounts_follow_the_document_language():
    from frigo_gestion_pro.app.reports.pdf_generator import _pdf_money

    assert "5 000,00" in _pdf_money(5000, "fr")
    assert "5,000.00" in _pdf_money(5000, "ar")
    assert "\u2066" not in _pdf_money(5000, "ar")
