"""Arabic text inside French or English documents keeps the line order of the document language."""
from frigo_gestion_pro.app.reports.pdf_generator import (
    _BASE_DIRECTION,
    _set_document_direction,
    _shape_arabic_for_basic_layout,
)


def test_document_direction_follows_the_language():
    token = _BASE_DIRECTION.set("R")
    try:
        _set_document_direction("fr")
        assert _BASE_DIRECTION.get() == "L"
        _set_document_direction("en")
        assert _BASE_DIRECTION.get() == "L"
        _set_document_direction("ar")
        assert _BASE_DIRECTION.get() == "R"
    finally:
        _BASE_DIRECTION.reset(token)


def test_arabic_name_inside_a_french_line_keeps_the_label_first():
    # Regression: "Client: <Arabic name>" printed the label after the name, because the line was forced right-to-left.
    shaped = _shape_arabic_for_basic_layout("Client: شركة الأمل للتوزيع", base_dir="L")
    assert shaped.startswith("Client:")


def test_phone_number_stays_in_one_piece_inside_arabic_text():
    # Regression: "+213 (0) 550 00 00 00" printed its groups in reverse order inside Arabic text.
    assert "+213 (0) 550 00 00 00" in _shape_arabic_for_basic_layout("هاتف: +213 (0) 550 00 00 00")
