"""Wording of the PDF documents: placeholders, French capitals and dates follow the language and the settings."""
from datetime import date

from frigo_gestion_pro.app.reports import pdf_generator as pg
from frigo_gestion_pro.app.utils import helpers


def test_empty_reference_uses_the_placeholder_of_each_language():
    assert pg._reference_text({}, pg._doc_labels("fr")) == "Non renseigné"
    assert pg._reference_text({}, pg._doc_labels("ar")) == "غير متوفر"
    assert pg._reference_text({"reference_number": "  "}, pg._doc_labels("en")) == "N/A"
    assert pg._reference_text({"reference": "CHQ-42"}, pg._doc_labels("fr")) == "CHQ-42"


def test_french_and_arabic_documents_never_print_the_english_placeholder():
    for lang in ("fr", "ar"):
        assert "N/A" not in pg._doc_labels(lang).values()
        assert "N/A" not in pg._bon_labels(lang).values()
    assert pg._doc_labels("en")["na"] == "N/A"
    assert pg._bon_labels("en")["na"] == "N/A"


def test_french_labels_use_sentence_case():
    labels = pg._doc_labels("fr")
    assert labels["method"] == "Mode de paiement"
    assert labels["paid"] == "Montant payé"
    assert labels["amount"] == "Montant encaissé"
    assert labels["subtotal"] == "Total hors taxes (HT)"
    assert labels["company_sign"] == "Cachet et signature de l'entreprise"
    assert labels["customer_sign"] == "Accusé de réception client"
    bons = pg._bon_labels("fr")
    assert bons["entry_date"] == "Date d'entrée"
    assert bons["exit_date"] == "Date de sortie"
    assert bons["calculated_fee"] == "Frais calculés"


def test_pdf_dates_follow_the_date_setting(monkeypatch):
    monkeypatch.delitem(helpers._ACTIVE_FORMAT_CONTEXT, "date_format", raising=False)
    assert pg._pdf_date(date(2026, 12, 10)) == "10/12/2026"
    assert pg._pdf_date("2026-12-10") == "10/12/2026"
    assert pg._pdf_date("30/09/2026") == "30/09/2026"
    assert pg._pdf_date(None) == "-"
    assert pg._pdf_date("  ") == "-"
    monkeypatch.setitem(helpers._ACTIVE_FORMAT_CONTEXT, "date_format", "YYYY-MM-DD")
    assert pg._pdf_date(date(2026, 12, 10)) == "2026-12-10"
