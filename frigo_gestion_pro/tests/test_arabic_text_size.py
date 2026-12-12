"""Arabic text in PDFs is drawn large enough to read, and never cut at the edge of its cell."""

from io import BytesIO

from PIL import Image as PILImage
from PIL import features
from reportlab.lib.styles import ParagraphStyle

from frigo_gestion_pro.app.reports import pdf_generator as pg


def _raqm_modes():
    # The libraqm path only runs where Pillow was built with libraqm.
    modes = [False]
    if features.check("raqm"):
        modes.insert(0, True)
    return modes


def test_shipped_arabic_size_factor_is_large_enough_to_read():
    # Arabic at the Latin size looked much smaller than the French text next to it.
    assert pg._ARABIC_SIZE_FACTOR >= 1.5


def test_arabic_size_factor_makes_the_line_taller(monkeypatch):
    style = ParagraphStyle("t", fontSize=8, leading=11)
    for raqm in _raqm_modes():
        monkeypatch.setattr(pg, "_raqm_available", lambda value=raqm: value)
        monkeypatch.setattr(pg, "_ARABIC_SIZE_FACTOR", 1.0)
        plain = pg._arabic_flowable("مرحبا", style, 60)
        monkeypatch.setattr(pg, "_ARABIC_SIZE_FACTOR", 1.5)
        larger = pg._arabic_flowable("مرحبا", style, 60)
        assert larger.drawHeight > plain.drawHeight


def test_a_token_wider_than_its_cell_is_broken_not_cut(monkeypatch):
    captured = {}

    class CapturingImage(pg.RLImage):
        def __init__(self, buffer, *args, **kwargs):
            captured["png"] = buffer.getvalue()
            super().__init__(buffer, *args, **kwargs)

    monkeypatch.setattr(pg, "RLImage", CapturingImage)
    style = ParagraphStyle("t", fontSize=8, leading=11)
    for raqm in _raqm_modes():
        monkeypatch.setattr(pg, "_raqm_available", lambda value=raqm: value)
        pg._arabic_flowable("ا" * 120, style, 30)
        picture = PILImage.open(BytesIO(captured["png"])).convert("RGBA")
        left, _top, right, _bottom = picture.getchannel("A").getbbox()
        # Nothing touches the left or right edge of the picture, so no letter is clipped.
        assert left > 0
        assert right < picture.width


def test_an_invoice_number_slightly_wider_than_its_cell_stays_on_one_line(monkeypatch):
    # Regression: "FACT-DZ-2026-000001" in the title was broken onto two lines at the larger size.
    style = ParagraphStyle("title", fontSize=16, leading=20)
    for raqm in _raqm_modes():
        monkeypatch.setattr(pg, "_raqm_available", lambda value=raqm: value)
        short = pg._arabic_flowable("FACT", style, 82)
        invoice_number = pg._arabic_flowable("FACT-DZ-2026-000001", style, 82)
        # Same height means one line: a number split in two would be taller.
        assert invoice_number.drawHeight == short.drawHeight
