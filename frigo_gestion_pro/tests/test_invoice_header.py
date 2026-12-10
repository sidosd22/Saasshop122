"""Legal identifiers in the invoice header keep each label next to its value when a line wraps."""
from frigo_gestion_pro.app.reports.pdf_generator import _legal_identifier_lines


def test_two_identifiers_per_line():
    parts = ["<b>RC:</b> 16/00-1234567", "<b>NIF:</b> 000000000000000", "<b>NIS:</b> 123456789012345"]
    assert _legal_identifier_lines(parts) == [
        "<b>RC:</b> 16/00-1234567 | <b>NIF:</b> 000000000000000",
        "<b>NIS:</b> 123456789012345",
    ]


def test_no_identifier_gives_no_line():
    assert _legal_identifier_lines([]) == []
