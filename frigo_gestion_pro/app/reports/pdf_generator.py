"""
Professional PDF Document & Invoice Generator using ReportLab
Supports Algerian commercial formatting, legal mentions, Freinte, and bilingual styling.
"""
import contextvars
import os
import re
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph as RLParagraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage,
)
from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.utils.helpers import currency_symbol, format_currency, format_date, format_weight
from frigo_gestion_pro.app.utils.logger import logger
from frigo_gestion_pro.app.utils.text import strip_bidi_controls


_QT_APP = None
_QT_FONT_READY = False
_ARABIC_FONT_FAMILY = "Noto Sans Arabic"
# Arabic lines are drawn with FreeSerif, whose letters look smaller than the Latin text
# at the same point size. This factor brings Arabic text to the size of the Latin text around it.
_ARABIC_SIZE_FACTOR = 1.5


def _contains_arabic(value: Any) -> bool:
    text = str(value or "")
    return any("\u0600" <= ch <= "\u06ff" or "\u0750" <= ch <= "\u077f" or "\ufb50" <= ch <= "\ufdff" for ch in text)


def _plain_text_for_qt(value: str) -> str:
    # Keep the document's intentional line breaks while allowing QTextDocument
    # to handle Arabic shaping, RTL ordering and mixed Arabic/Latin content.
    import re
    value = value.replace("<br/>", "<br>").replace("<br />", "<br>")
    value = re.sub(r"<i>(.*?)</i>", r"<em>\1</em>", value, flags=re.S)
    return value


def _ensure_qt_arabic() -> None:
    global _QT_APP, _QT_FONT_READY
    if _QT_APP is None:
        import os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        _QT_APP = QApplication.instance() or QApplication([])
    if not _QT_FONT_READY:
        from PySide6.QtGui import QFontDatabase
        from pathlib import Path
        from frigo_gestion_pro.app.utils.assets import assets_dir
        font_dir = assets_dir() / "fonts"
        for name in ("NotoSansArabic-Regular.ttf", "NotoSansArabic-Bold.ttf"):
            path = font_dir / name
            if path.exists():
                QFontDatabase.addApplicationFont(str(path))
        _QT_FONT_READY = True


def _raqm_available() -> bool:
    """True when Pillow was built with libraqm (native Arabic shaping + bidi)."""
    from PIL import features
    try:
        return bool(features.check("raqm"))
    except Exception:
        return False


# Latin words, numbers, dates, plates, phone numbers and references, such as 00000-16-000,
# +213 (0) 550 00 00 00 or #BE-0001. A phone number stays in one piece, so its order holds.
_LTR_TOKEN = re.compile(r"[+#]?[A-Za-z0-9][A-Za-z0-9 ()+\-/.:,_#]*[A-Za-z0-9)]|[+#]?[A-Za-z0-9]")
# Left-to-right mark: invisible, and it tells the bidi algorithm that a token is Latin.
_LRM = "\u200e"
# Direction of the paragraphs being drawn: "R" in Arabic documents, "L" in French and English ones,
# where an Arabic name must sit inside a left-to-right line. Each generator sets it first.
_BASE_DIRECTION: contextvars.ContextVar = contextvars.ContextVar("pdf_base_direction", default="R")


def _set_document_direction(lang: str) -> None:
    """Right-to-left only for Arabic documents."""
    _BASE_DIRECTION.set("R" if (lang or "").lower() == "ar" else "L")


def _mark_latin_tokens(text: str) -> str:
    """Wrap each Latin token in left-to-right marks so bidi keeps its characters in order."""
    return _LTR_TOKEN.sub(lambda m: f"{_LRM}{m.group(0)}{_LRM}", text)


def _shape_arabic_for_basic_layout(text: str, base_dir: str = "R") -> str:
    """Reshape and reorder Arabic for Pillow's basic layout engine (no libraqm).

    Used on builds such as the default Windows wheels, where libraqm is absent.
    Bidi isolate controls are removed first. Each Latin token is marked
    left-to-right, because python-bidi would otherwise reverse sequences such as
    00000-16-000 inside Arabic text. A shaping failure must not stop the document:
    the cleaned text is returned unshaped instead.
    """
    import arabic_reshaper
    from bidi.algorithm import get_display

    clean = strip_bidi_controls(text)
    try:
        # base_dir="R": without it python-bidi takes the direction from a leading Latin
        # word, so "Zone Industrielle | هاتف: 0550000000" would print left to right.
        shaped = get_display(arabic_reshaper.reshape(_mark_latin_tokens(clean)), base_dir=base_dir)
        return shaped.replace(_LRM, "")
    except Exception as exc:  # AssertionError from python-bidi and similar
        logger.warning(f"Arabic shaping fallback used: {exc}")
        return clean


def _prepare_arabic_for_raqm(text: str) -> str:
    """Text for libraqm, which shapes and orders Arabic itself; only Latin tokens get marks.

    Without the marks, raqm also reverses dates, plates and amounts inside Arabic
    text (2026-12-10 printed as 10-12-2026). The marks have no visible glyph.
    """
    return _mark_latin_tokens(strip_bidi_controls(text))


def _break_token(token: str, fits) -> list:
    """Splits one token into consecutive pieces that each fit the width test `fits`."""
    pieces = []
    current = ""
    for char in token:
        if current and not fits(current + char):
            pieces.append(current)
            current = char
        else:
            current += char
    if current:
        pieces.append(current)
    return pieces


def _arabic_flowable(html: str, style: ParagraphStyle, max_width_mm: float = 82.0):
    """Render Arabic/mixed text with Pillow+RAQM and embed it sharply in the PDF.

    Pillow in the supported runtime is built with libraqm, which performs the
    actual Arabic shaping and bidirectional layout. This avoids an extra
    runtime dependency while keeping ReportLab's normal text for Latin cells.
    """
    from io import BytesIO
    import html as html_lib
    from PIL import Image as PILImage, ImageDraw, ImageFont
    from reportlab.lib.utils import ImageReader

    from frigo_gestion_pro.app.utils.assets import assets_dir
    font_dir = assets_dir() / "fonts"
    font_path = font_dir / ("FreeSerifBold.ttf" if "<b>" in html else "FreeSerif.ttf")
    if not font_path.exists():
        raise RuntimeError(f"Bundled Arabic font missing: {font_path}")

    text = html.replace("<br/>", "\n").replace("<br />", "\n").replace("<br>", "\n")
    text = re.sub(r"<[^>]+>", "", text)
    text = html_lib.unescape(text)

    scale = 4
    font_px = max(28, int(style.fontSize * _ARABIC_SIZE_FACTOR * scale))
    max_width_px = max(160, int(max_width_mm / 25.4 * 72 * scale))
    draw_probe = ImageDraw.Draw(PILImage.new("RGBA", (10, 10), (255, 255, 255, 0)))
    use_raqm = _raqm_available()
    # With libraqm, Pillow shapes and orders the text itself. Without it, the text
    # is shaped beforehand and drawn with the basic layout engine. The font must use
    # the same engine, otherwise Pillow would reorder text that is already visual.
    layout_engine = ImageFont.Layout.RAQM if use_raqm else ImageFont.Layout.BASIC
    font = ImageFont.truetype(str(font_path), font_px, layout_engine=layout_engine)
    # The line direction follows the document: right-to-left in Arabic documents, left-to-right
    # in French and English ones, so that their labels keep the order of the language.
    base = _BASE_DIRECTION.get()
    if use_raqm:
        shape = _prepare_arabic_for_raqm
        layout_kwargs = {"direction": "rtl" if base == "R" else "ltr", "language": "ar"}
    else:
        def shape(value: str) -> str:
            return _shape_arabic_for_basic_layout(value, base)
        layout_kwargs = {}
    anchor = "ra" if base == "R" else "la"

    def width_of(value: str) -> int:
        bbox = draw_probe.textbbox((0, 0), shape(value), font=font, **layout_kwargs)
        return bbox[2] - bbox[0]

    def fits(value: str) -> bool:
        return width_of(value) <= max_width_px

    # A token wider than the cell (an invoice number, for example) first makes the whole text a
    # little smaller, down to 75% of its size, so that it stays on one line. Only a token that is
    # still too wide at that size is broken, below.
    floor_px = max(12, int(font_px * 0.75))
    widest = max((width_of(word) for word in text.split()), default=0)
    while widest > max_width_px and font_px > floor_px:
        font_px = max(floor_px, int(font_px * max_width_px / widest * 0.97))
        font = ImageFont.truetype(str(font_path), font_px, layout_engine=layout_engine)
        widest = max((width_of(word) for word in text.split()), default=0)

    # Wrap by measured RTL width, preserving explicit line breaks. A token wider than the
    # cell (a long number or e-mail address) is broken into pieces that fit, so that no
    # letter is cut at the edge of the image.
    lines = []
    for raw_line in text.split("\n"):
        words = raw_line.split()
        if not words:
            lines.append("")
            continue
        current = ""
        for word in words:
            pieces = [word] if fits(word) else _break_token(word, fits)
            for piece in pieces:
                candidate = piece if not current else current + " " + piece
                if current and not fits(candidate):
                    lines.append(current)
                    current = piece
                else:
                    current = candidate
        lines.append(current)

    line_height = max(font_px + 8, int(style.leading * _ARABIC_SIZE_FACTOR * scale))
    padding = 8 * scale
    image_h = max(line_height + padding, len(lines) * line_height + padding)
    image = PILImage.new("RGBA", (max_width_px + padding, image_h), (255, 255, 255, 0))
    draw = ImageDraw.Draw(image)
    y = padding // 2
    text_color = (45, 55, 72, 255)
    try:
        c = style.textColor
        text_color = (int(c.red * 255), int(c.green * 255), int(c.blue * 255), 255)
    except Exception:
        pass
    for line in lines:
        x_pos = image.width - padding // 2 if base == "R" else padding // 2
        draw.text((x_pos, y), shape(line), font=font, fill=text_color, anchor=anchor, **layout_kwargs)
        y += line_height

    buffer = BytesIO()
    image.save(buffer, "PNG")
    buffer.seek(0)
    width_pt = min(max_width_mm * mm, image.width / scale)
    height_pt = image.height / scale
    img = RLImage(buffer, width=width_pt, height=height_pt)
    img.hAlign = "RIGHT" if base == "R" else "LEFT"
    return img


def Paragraph(text: Any, style: ParagraphStyle, *args, **kwargs):
    """Drop-in Paragraph replacement with Arabic-safe rendering and cell-aware width.

    Bidi isolate controls pasted by users are removed first: the Latin fonts have
    no glyph for them and would print them as empty boxes.
    """
    max_width_mm = float(kwargs.pop("max_width_mm", 82.0))
    text = strip_bidi_controls(text)
    if _contains_arabic(text):
        return _arabic_flowable(str(text), style, max_width_mm=max_width_mm)
    return RLParagraph(text, style, *args, **kwargs)


def _signature_line(styles, lang: str):
    """Underline below a signature label. In Arabic it is right-aligned, like the label, so the two line up."""
    line_style = ParagraphStyle(
        "signature_line",
        parent=styles["body"],
        alignment=TA_RIGHT if lang == "ar" else TA_LEFT,
    )
    return Paragraph("<br/><br/><br/>___________________________", line_style)


def _currency_code(data: Optional[Dict[str, Any]] = None) -> str:
    """Return the document currency code without hard-coding DZD in regional PDFs."""
    data = data or {}
    return str(data.get("currency_code") or data.get("currency") or "DZD")


def _money(value: Any, default: str = "0.00") -> Decimal:
    """Normalize a monetary value using Decimal and deterministic financial rounding."""
    try:
        dec = Decimal(str(value if value is not None else default))
    except Exception as exc:
        raise ValueError("Invalid monetary value in PDF data.") from exc
    if not dec.is_finite():
        raise ValueError("Invalid non-finite monetary value in PDF data.")
    return dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _doc_labels(lang: str) -> Dict[str, str]:
    """Stable document labels for official PDFs; user data remains untouched."""
    lang = (lang or "fr").lower()
    if lang == "ar":
        return {
            "invoice": "فاتورة", "payment_receipt": "وصل قبض", "customer": "الزبون", "company": "الشركة", "individual": "فرد",
            "address": "العنوان", "tax_id": "المعرف الجبائي", "invoice_date": "تاريخ الفاتورة",
            "due_date": "تاريخ الاستحقاق", "status": "الحالة", "description": "بيان الخدمة",
            "quantity": "الكمية", "unit_price": "سعر الوحدة قبل الضريبة", "subtotal": "الإجمالي خارج الضريبة",
            "tax": "الضريبة", "total": "الإجمالي شامل الضريبة", "paid": "المبلغ المدفوع",
            "balance": "الرصيد المتبقي", "amount": "المبلغ المحصل", "method": "طريقة الدفع",
            "reference": "المرجع", "notes": "ملاحظات", "company_sign": "ختم وتوقيع الشركة",
            "customer_sign": "توقيع الزبون", "total_notice": "تم تحرير هذه الفاتورة بمبلغ إجمالي قدره",
            "cashier_sign": "توقيع أمين الصندوق / المحاسب", "customer_receipt_sign": "توقيع الزبون / المودع",
            "number": "رقم", "phone": "هاتف", "email": "البريد الإلكتروني",
            "line_total": "الإجمالي قبل الضريبة", "tax_default": "الرسم على القيمة المضافة",
            "payment_date": "تاريخ الدفع", "payment_note": "سداد خدمات التخزين المبرد",
            "na": "غير متوفر",
        }
    if lang == "en":
        return {
            "invoice": "INVOICE", "payment_receipt": "PAYMENT RECEIPT", "customer": "Customer", "company": "Company", "individual": "Individual",
            "address": "Address", "tax_id": "Tax ID", "invoice_date": "Invoice Date", "due_date": "Due Date",
            "status": "Status", "description": "Service Description", "quantity": "Quantity",
            "unit_price": "Unit Price Excl. Tax", "subtotal": "Subtotal Excl. Tax", "tax": "Tax",
            "total": "Total Incl. Tax", "paid": "Paid", "balance": "Balance Due", "amount": "Amount Received",
            "method": "Payment Method", "reference": "Reference", "notes": "Notes",
            "company_sign": "Company Stamp & Signature", "customer_sign": "Customer Acknowledgement",
            "total_notice": "This invoice is issued for the total amount of",
            "cashier_sign": "Cashier / Accountant Signature", "customer_receipt_sign": "Customer / Depositor Signature",
            "number": "No.", "phone": "Tel", "email": "Email",
            "line_total": "Total Excl. Tax", "tax_default": "VAT",
            "payment_date": "Payment Date", "payment_note": "Payment for cold storage services",
            "na": "N/A",
        }
    return {
        "invoice": "FACTURE", "payment_receipt": "REÇU DE PAIEMENT", "customer": "Client", "company": "Société", "individual": "Particulier",
        "address": "Adresse", "tax_id": "Identifiant fiscal", "invoice_date": "Date de facture",
        "due_date": "Date d'échéance", "status": "Statut", "description": "Désignation des prestations",
        "quantity": "Quantité", "unit_price": "Prix unit. HT", "subtotal": "Total hors taxes (HT)",
        "tax": "Taxe", "total": "TOTAL TTC", "paid": "Montant payé", "balance": "SOLDE RESTANT DÛ",
        "amount": "Montant encaissé", "method": "Mode de paiement", "reference": "Référence", "notes": "Observations",
        "company_sign": "Cachet et signature de l'entreprise", "customer_sign": "Accusé de réception client",
        "total_notice": "Arrêtée la présente facture à la somme TTC de",
        "cashier_sign": "Signature Caissier / Comptable", "customer_receipt_sign": "Signature Client / Déposant",
        "number": "N°", "phone": "Tél", "email": "Email",
        "line_total": "Total HT", "tax_default": "TVA",
        "payment_date": "Date de paiement", "payment_note": "Règlement prestations de stockage frigorifique",
        "na": "Non renseigné",
    }


def _bon_labels(lang: str) -> Dict[str, str]:
    """Labels of the delivery notes (bon d'entrée and bon de sortie) in French, Arabic or English."""
    lang = (lang or "fr").lower()
    if lang == "ar":
        return {
            "phone": "هاتف", "entry_title": "بون دخول إلى غرفة التبريد", "exit_title": "بون خروج من المخزون",
            "customer": "الزبون", "entry_date": "تاريخ الدخول", "exit_date": "تاريخ الخروج",
            "driver": "السائق", "driver_receiver": "السائق / المستلم", "plate": "رقم التسجيل",
            "storage_days": "مدة التخزين", "days": "يوم", "calculated_fee": "الرسوم المحتسبة", "na": "غير متوفر",
            "lot_no": "رقم الدفعة", "lot": "الدفعة", "product": "المنتج", "chamber": "الغرفة", "boxes": "الصناديق",
            "gross_weight": "الوزن الإجمالي (كغ)", "shrinkage_rate": "نسبة الفاقد", "shrinkage_kg": "الفاقد (كغ)",
            "net_weight": "الوزن الصافي (كغ)", "amount": "المبلغ", "total": "المجموع", "total_exit": "مجموع الخروج",
            "sign_warehouse": "توقيع مسؤول المستودع / أمين المخزن", "sign_depositor": "توقيع المودع / الزبون وموافقته",
            "sign_cold": "توقيع مسؤول غرفة التبريد", "sign_release": "توقيع الزبون وإبراء الذمة",
        }
    if lang == "en":
        return {
            "phone": "Tel", "entry_title": "COLD ROOM ENTRY NOTE", "exit_title": "STOCK EXIT NOTE",
            "customer": "Customer", "entry_date": "Entry Date", "exit_date": "Exit Date",
            "driver": "Driver", "driver_receiver": "Driver / Receiver", "plate": "Vehicle Plate",
            "storage_days": "Storage Duration", "days": "days", "calculated_fee": "Calculated Fee", "na": "N/A",
            "lot_no": "Lot No.", "lot": "Lot", "product": "Product", "chamber": "Chamber", "boxes": "Boxes",
            "gross_weight": "Gross Weight (kg)", "shrinkage_rate": "Shrinkage Rate", "shrinkage_kg": "Shrinkage (kg)",
            "net_weight": "Net Weight (kg)", "amount": "Amount", "total": "TOTAL", "total_exit": "TOTAL EXIT",
            "sign_warehouse": "Warehouse Manager / Storekeeper Signature", "sign_depositor": "Depositor / Customer Signature & Approval",
            "sign_cold": "Cold Room Manager Signature", "sign_release": "Customer Signature & Release",
        }
    return {
        "phone": "Tél", "entry_title": "BON D'ENTRÉE EN CHAMBRE FROIDE", "exit_title": "BON DE SORTIE DE STOCK",
        "customer": "Client", "entry_date": "Date d'entrée", "exit_date": "Date de sortie",
        "driver": "Chauffeur", "driver_receiver": "Chauffeur / réceptionnaire", "plate": "Matricule",
        "storage_days": "Durée de stockage", "days": "jours", "calculated_fee": "Frais calculés", "na": "Non renseigné",
        "lot_no": "N° lot", "lot": "Lot", "product": "Produit", "chamber": "Chambre", "boxes": "Caisses",
        "gross_weight": "Poids brut (kg)", "shrinkage_rate": "Taux de freinte", "shrinkage_kg": "Freinte (kg)",
        "net_weight": "Poids net (kg)", "amount": "Montant", "total": "TOTAL", "total_exit": "TOTAL SORTIE",
        "sign_warehouse": "Visa responsable entrepôt / magasinier", "sign_depositor": "Signature et accord du déposant / client",
        "sign_cold": "Visa responsable frigo", "sign_release": "Signature et décharge client",
    }


def _document_language(data: Optional[Dict[str, Any]] = None, company: Optional[Dict[str, Any]] = None) -> str:
    """Language of a delivery note: an explicit value wins, otherwise the application language."""
    for source in (data or {}, company or {}):
        value = source.get("language")
        if value:
            return str(value).lower()
    return (get_translator().current_locale or "fr").lower()


def _pdf_money(value: Any, lang: str) -> str:
    """Amount in the document language: 'DA' with comma decimals in French, '\u062f.\u062c' in Arabic, the currency code in English."""
    return format_currency(value, locale=(lang or "fr").lower()).replace("\u2066", "").replace("\u2069", "")


def _pdf_number(value: Any, lang: str, decimals: int = 2) -> str:
    """Quantity or rate in the document language: comma decimals in French, dot decimals otherwise."""
    text = f"{float(value or 0):,.{decimals}f}"
    return text.replace(",", " ").replace(".", ",") if (lang or "").lower() == "fr" else text


def _or_dash(value) -> str:
    """Text for a printed field: empty or missing values show as a dash, never 'None'."""
    if value is None:
        return "-"
    text = str(value).strip()
    return text if text and text.lower() != "none" else "-"


def _pdf_date(value: Any) -> str:
    """A date in the format chosen in the settings (DD/MM/YYYY by default). Empty values show a dash.

    Accepts date objects and ISO text such as 2026-12-10. Other text, such as 30/09/2026, is printed as it is.
    """
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return "-"
        try:
            value = date.fromisoformat(text[:10])
        except ValueError:
            return _or_dash(text)
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return format_date(value, locale="en")
    return _or_dash(value)


def _reference_text(data: Dict[str, Any], labels: Dict[str, str]) -> str:
    """Payment reference, or the 'not provided' word of the document language when it is empty."""
    text = str(data.get("reference_number") or data.get("reference") or "").strip()
    return text or labels["na"]


def _labelled(label: str, value) -> str:
    """'Label: value' for a real value, otherwise an empty string (no dangling labels)."""
    text = _or_dash(value)
    return f"{label}: {text}" if text != "-" else ""


def _join_parts(*parts: str, sep: str = " | ") -> str:
    """Join the non-empty parts only, so empty company fields leave no separators."""
    return sep.join(part for part in parts if part)


def _legal_identifier_lines(parts: List[str]) -> List[str]:
    """Group legal identifiers two per line, so a label never wraps away from its value."""
    return [" | ".join(parts[i:i + 2]) for i in range(0, len(parts), 2)]


def _company_header(name: str, *lines: str) -> str:
    """Bold company name followed by each non-empty line, separated by line breaks."""
    return "<br/>".join([f"<b>{name}</b>", *(line for line in lines if line)])


_STATUS_LABELS = {
    "fr": {
        "ISSUED": "Émise", "UNPAID": "Impayée", "PARTIALLY_PAID": "Partiellement payée",
        "PAID": "Payée", "CANCELLED": "Annulée",
    },
    "ar": {
        "ISSUED": "صادرة", "UNPAID": "غير مدفوعة", "PARTIALLY_PAID": "مدفوعة جزئياً",
        "PAID": "مدفوعة", "CANCELLED": "ملغاة",
    },
    "en": {
        "ISSUED": "Issued", "UNPAID": "Unpaid", "PARTIALLY_PAID": "Partially paid",
        "PAID": "Paid", "CANCELLED": "Cancelled",
    },
}


def _status_label(status, lang: str = "fr") -> str:
    """Invoice status in the document language."""
    code = getattr(status, "value", status)
    labels = _STATUS_LABELS.get((lang or "fr").lower(), _STATUS_LABELS["fr"])
    return labels.get(str(code), _or_dash(code))


# Legal identifiers of the company (RC, NIF, NIS, AI) in Arabic documents; other keys keep their code.
_LEGAL_LABELS_AR = {
    "RC": "السجل التجاري", "NIF": "رقم التعريف الجبائي",
    "NIS": "رقم التعريف الإحصائي", "AI": "رقم المادة الجبائية",
}

_PAYMENT_METHOD_LABELS = {
    "fr": {"CASH": "Espèces", "CHECK": "Chèque", "BANK": "Chèque", "CCP": "CCP", "TRANSFER": "Virement",
           "BANK_TRANSFER": "Virement", "CARD": "Carte bancaire", "OTHER": "Autre"},
    "ar": {"CASH": "نقداً", "CHECK": "شيك", "BANK": "شيك", "CCP": "CCP", "TRANSFER": "تحويل بنكي",
           "BANK_TRANSFER": "تحويل بنكي", "CARD": "بطاقة بنكية", "OTHER": "أخرى"},
    "en": {"CASH": "Cash", "CHECK": "Cheque", "BANK": "Cheque", "CCP": "CCP", "TRANSFER": "Bank transfer",
           "BANK_TRANSFER": "Bank transfer", "CARD": "Card", "OTHER": "Other"},
}
# Older screens store French spellings; they map to the same codes.
_PAYMENT_METHOD_ALIASES = {"ESPECES": "CASH", "CHEQUE": "CHECK", "VIREMENT": "TRANSFER", "CARTE_BANCAIRE": "CARD"}


def _payment_method_label(method, lang: str = "fr") -> str:
    """Payment mode in the document language; an unknown value is printed as entered."""
    raw = str(getattr(method, "value", method) or "").strip()
    code = _PAYMENT_METHOD_ALIASES.get(raw.upper(), raw.upper())
    labels = _PAYMENT_METHOD_LABELS.get((lang or "fr").lower(), _PAYMENT_METHOD_LABELS["fr"])
    return labels.get(code, raw or "-")


class PDFReportGenerator:
    """Generates official printable receipts, invoices, and warehouse manifests."""

    def __init__(self):
        self.translator = get_translator()

    def _get_styles(self):
        styles = getSampleStyleSheet()
        normal = styles["Normal"]
        
        title_style = ParagraphStyle(
            "DocTitle",
            parent=normal,
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=colors.HexColor("#1A365D"),
            alignment=1,  # Center
        )
        
        subtitle_style = ParagraphStyle(
            "DocSubTitle",
            parent=normal,
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#4A5568"),
            alignment=1,
        )

        header_style = ParagraphStyle(
            "HeaderCell",
            parent=normal,
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=colors.white,
            alignment=1,
        )

        body_style = ParagraphStyle(
            "BodyCell",
            parent=normal,
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#2D3748"),
        )

        body_bold = ParagraphStyle(
            "BodyBold",
            parent=normal,
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#1A202C"),
        )

        return {
            "title": title_style,
            "subtitle": subtitle_style,
            "header": header_style,
            "body": body_style,
            "body_bold": body_bold,
        }

    def generate_entry_receipt_pdf(
        self,
        shipment_data: Dict[str, Any],
        company_profile: Dict[str, str],
        output_path: str,
    ) -> str:
        """Generates Bon d'Entrée (receipt for an initial storage deposit) in the application language."""
        lang = _document_language(shipment_data, company_profile)
        _set_document_direction(lang)
        L = _bon_labels(lang)
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
        )
        styles = self._get_styles()
        story = []

        c_name = company_profile.get("company_name", "FRIGO MANAGER")
        c_addr = company_profile.get("company_address", "Zone Industrielle, Algérie")
        c_phone = company_profile.get("company_phone", "")
        c_rc = company_profile.get("company_rc", "")
        c_nif = company_profile.get("company_nif", "")

        header_text = _company_header(
            c_name or "FRIGO MANAGER",
            _join_parts(c_addr, _labelled(L["phone"], c_phone)),
            _join_parts(_labelled("RC", c_rc), _labelled("NIF", c_nif)),
        )
        story.append(Paragraph(header_text, styles["subtitle"]))
        story.append(Spacer(1, 4 * mm))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#2B6CB0")))
        story.append(Spacer(1, 4 * mm))

        story.append(Paragraph(f"{L['entry_title']} #{shipment_data.get('shipment_number') or '-'}", styles["title"]))
        story.append(Spacer(1, 4 * mm))

        info_data = [
            [
                Paragraph(f"<b>{L['customer']}:</b> {_or_dash(shipment_data.get('customer_name'))}", styles["body"], max_width_mm=84),
                Paragraph(f"<b>{L['entry_date']}:</b> {_pdf_date(shipment_data.get('shipment_date'))}", styles["body"], max_width_mm=84),
            ],
            [
                Paragraph(f"<b>{L['driver']}:</b> {shipment_data.get('driver_name') or L['na']}", styles["body"], max_width_mm=84),
                Paragraph(f"<b>{L['plate']}:</b> {shipment_data.get('vehicle_plate') or L['na']}", styles["body"], max_width_mm=84),
            ],
        ]
        info_table = Table(info_data, colWidths=[90 * mm, 90 * mm])
        info_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7FAFC")),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 6 * mm))

        items_header = [
            Paragraph(L["lot_no"], styles["header"], max_width_mm=26),
            Paragraph(L["product"], styles["header"], max_width_mm=41),
            Paragraph(L["chamber"], styles["header"], max_width_mm=21),
            Paragraph(L["boxes"], styles["header"], max_width_mm=21),
            Paragraph(L["gross_weight"], styles["header"], max_width_mm=26),
            Paragraph(L["shrinkage_rate"], styles["header"], max_width_mm=21),
        ]
        items_rows = [items_header]

        for item in shipment_data.get("items", []):
            items_rows.append([
                Paragraph(_or_dash(item.get("batch_number")), styles["body"], max_width_mm=26),
                Paragraph(_or_dash(item.get("product_name")), styles["body"], max_width_mm=41),
                Paragraph(_or_dash(item.get("chamber_code")), styles["body"], max_width_mm=21),
                Paragraph(str(item.get("box_count", 0)), styles["body"], max_width_mm=21),
                Paragraph(format_weight(item.get("weight_kg", 0.0), locale=lang), styles["body_bold"], max_width_mm=26),
                Paragraph(f"{_pdf_number(item.get('freinte_percentage', 0.0), lang, 1)} %", styles["body"], max_width_mm=21),
            ])

        items_rows.append([
            Paragraph(f"<b>{L['total']}</b>", styles["body_bold"], max_width_mm=26),
            Paragraph("", styles["body"]),
            Paragraph("", styles["body"]),
            Paragraph(f"<b>{shipment_data.get('total_box_count', 0)}</b>", styles["body_bold"], max_width_mm=21),
            Paragraph(f"<b>{format_weight(shipment_data.get('total_weight_kg', 0.0), locale=lang)}</b>", styles["body_bold"], max_width_mm=26),
            Paragraph("", styles["body"]),
        ])

        col_w = [30 * mm, 45 * mm, 25 * mm, 25 * mm, 30 * mm, 25 * mm]
        items_table = Table(items_rows, colWidths=col_w)
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B6CB0")),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#EDF2F7")),
        ]))
        story.append(items_table)
        story.append(Spacer(1, 10 * mm))

        sig_data = [
            [
                Paragraph(f"<b>{L['sign_warehouse']}</b>", styles["body"], max_width_mm=84),
                Paragraph(f"<b>{L['sign_depositor']}</b>", styles["body"], max_width_mm=84),
            ],
            [
                _signature_line(styles, lang),
                _signature_line(styles, lang),
            ],
        ]
        sig_table = Table(sig_data, colWidths=[90 * mm, 90 * mm])
        story.append(sig_table)

        doc.build(story)
        logger.info(f"Bon d'entrée PDF generated: {output_path}")
        return output_path

    def generate_exit_receipt_pdf(
        self,
        shipment_data: Dict[str, Any],
        company_profile: Dict[str, str],
        output_path: str,
    ) -> str:
        """Generates Bon de Sortie (exit receipt with duration, shrinkage deduction and billing) in the application language."""
        lang = _document_language(shipment_data, company_profile)
        _set_document_direction(lang)
        L = _bon_labels(lang)
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
        )
        styles = self._get_styles()
        story = []

        c_name = company_profile.get("company_name", "FRIGO MANAGER")
        c_addr = company_profile.get("company_address", "Zone Industrielle, Algérie")
        c_phone = company_profile.get("company_phone", "")
        c_rc = company_profile.get("company_rc", "")
        c_nif = company_profile.get("company_nif", "")

        header_text = _company_header(
            c_name or "FRIGO MANAGER",
            _join_parts(c_addr, _labelled(L["phone"], c_phone)),
            _join_parts(_labelled("RC", c_rc), _labelled("NIF", c_nif)),
        )
        story.append(Paragraph(header_text, styles["subtitle"]))
        story.append(Spacer(1, 4 * mm))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#C53030")))
        story.append(Spacer(1, 4 * mm))

        story.append(Paragraph(f"{L['exit_title']} #{shipment_data.get('shipment_number') or '-'}", styles["title"]))
        story.append(Spacer(1, 4 * mm))

        info_data = [
            [
                Paragraph(f"<b>{L['customer']}:</b> {_or_dash(shipment_data.get('customer_name'))}", styles["body"], max_width_mm=84),
                Paragraph(f"<b>{L['exit_date']}:</b> {_pdf_date(shipment_data.get('shipment_date'))}", styles["body"], max_width_mm=84),
            ],
            [
                Paragraph(f"<b>{L['driver_receiver']}:</b> {shipment_data.get('driver_name') or L['na']}", styles["body"], max_width_mm=84),
                Paragraph(f"<b>{L['plate']}:</b> {shipment_data.get('vehicle_plate') or L['na']}", styles["body"], max_width_mm=84),
            ],
            [
                Paragraph(f"<b>{L['storage_days']}:</b> {shipment_data.get('duration_days') or 0} {L['days']}", styles["body"], max_width_mm=84),
                Paragraph(f"<b>{L['calculated_fee']}:</b> {_pdf_money(shipment_data.get('calculated_fee', 0.0), lang)}", styles["body_bold"], max_width_mm=84),
            ],
        ]
        info_table = Table(info_data, colWidths=[90 * mm, 90 * mm])
        info_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF5F5")),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#FEB2B2")),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 6 * mm))

        items_header = [
            Paragraph(L["lot"], styles["header"], max_width_mm=21),
            Paragraph(L["product"], styles["header"], max_width_mm=31),
            Paragraph(L["boxes"], styles["header"], max_width_mm=14),
            Paragraph(L["gross_weight"], styles["header"], max_width_mm=22),
            Paragraph(L["shrinkage_kg"], styles["header"], max_width_mm=20),
            Paragraph(L["net_weight"], styles["header"], max_width_mm=22),
            Paragraph(f"{L['amount']} ({currency_symbol(lang)})", styles["header"], max_width_mm=22),
        ]
        items_rows = [items_header]

        for item in shipment_data.get("items", []):
            items_rows.append([
                Paragraph(_or_dash(item.get("batch_number")), styles["body"], max_width_mm=21),
                Paragraph(_or_dash(item.get("product_name")), styles["body"], max_width_mm=31),
                Paragraph(str(item.get("box_count", 0)), styles["body"], max_width_mm=14),
                Paragraph(format_weight(item.get("weight_kg", 0.0), locale=lang), styles["body"], max_width_mm=22),
                Paragraph(format_weight(item.get("freinte_weight_kg", 0.0), locale=lang), styles["body"], max_width_mm=20),
                Paragraph(format_weight(item.get("net_weight_kg", 0.0), locale=lang), styles["body_bold"], max_width_mm=22),
                Paragraph(_pdf_money(item.get("line_total", 0.0), lang), styles["body"], max_width_mm=22),
            ])

        items_rows.append([
            Paragraph(f"<b>{L['total_exit']}</b>", styles["body_bold"], max_width_mm=21),
            Paragraph("", styles["body"]),
            Paragraph(f"<b>{shipment_data.get('total_box_count', 0)}</b>", styles["body_bold"], max_width_mm=14),
            Paragraph(f"<b>{format_weight(shipment_data.get('total_weight_kg', 0.0), locale=lang)}</b>", styles["body_bold"], max_width_mm=22),
            Paragraph(f"<b>{format_weight(shipment_data.get('freinte_kg', 0.0), locale=lang)}</b>", styles["body_bold"], max_width_mm=20),
            Paragraph(f"<b>{format_weight(shipment_data.get('net_weight_kg', 0.0), locale=lang)}</b>", styles["body_bold"], max_width_mm=22),
            Paragraph(f"<b>{_pdf_money(shipment_data.get('calculated_fee', 0.0), lang)}</b>", styles["body_bold"], max_width_mm=22),
        ])

        col_w = [25 * mm, 35 * mm, 18 * mm, 26 * mm, 24 * mm, 26 * mm, 26 * mm]
        items_table = Table(items_rows, colWidths=col_w)
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#C53030")),
            ("PADDING", (0, 0), (-1, -1), 4),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#FEB2B2")),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#FED7D7")),
        ]))
        story.append(items_table)
        story.append(Spacer(1, 10 * mm))

        sig_data = [
            [
                Paragraph(f"<b>{L['sign_cold']}</b>", styles["body"], max_width_mm=84),
                Paragraph(f"<b>{L['sign_release']}</b>", styles["body"], max_width_mm=84),
            ],
            [
                _signature_line(styles, lang),
                _signature_line(styles, lang),
            ],
        ]
        sig_table = Table(sig_data, colWidths=[90 * mm, 90 * mm])
        story.append(sig_table)

        doc.build(story)
        logger.info(f"Bon de sortie PDF generated: {output_path}")
        return output_path

    def generate_invoice_pdf(
        self,
        invoice_data: Dict[str, Any],
        company_profile: Dict[str, str],
        output_path: str,
    ) -> str:
        """Generates Official Commercial Invoice with Algerian legal tax mentions."""
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
        )
        styles = self._get_styles()
        story = []
        lang = _document_language(invoice_data, company_profile)
        _set_document_direction(lang)
        L = _doc_labels(lang)

        c_name = company_profile.get("company_name", "FRIGO MANAGER")
        c_addr = company_profile.get("company_address", "")
        c_phone = company_profile.get("company_phone", "")
        c_email = company_profile.get("company_email", "")

        # Build dynamic statutory legal identifiers
        legal_parts = []
        for k, v in company_profile.items():
            if k.startswith("company_") and k not in ("company_name", "company_address", "company_phone", "company_email") and v:
                code = k.replace("company_", "").upper()
                label = _LEGAL_LABELS_AR.get(code, code) if lang == "ar" else code
                legal_parts.append(f"<b>{label}:</b> {v}")

        header_text = _company_header(
            c_name or "FRIGO MANAGER",
            _join_parts(c_addr, _labelled(L["phone"], c_phone), _labelled(L["email"], c_email)),
            *_legal_identifier_lines(legal_parts),
        )

        story.append(Paragraph(header_text, styles["subtitle"], max_width_mm=176))
        story.append(Spacer(1, 4 * mm))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2C5282")))
        story.append(Spacer(1, 4 * mm))

        story.append(Paragraph(f"{L['invoice']} {L['number']} {invoice_data.get('invoice_number')}", styles["title"]))
        story.append(Spacer(1, 4 * mm))

        cust = invoice_data.get("customer", {})
        info_data = [
            [
                Paragraph(
                    f"<b>{L['customer']}:</b> {_or_dash(cust.get('name'))}<br/>"
                    f"<b>{L['company']}:</b> {cust.get('company') or L['individual']}<br/>"
                    f"<b>{L['address']}:</b> {_or_dash(cust.get('address'))}<br/>"
                    f"<b>{L['tax_id']}:</b> {_or_dash(cust.get('tax_identifier', cust.get('nif')))}",
                    styles["body"],
                ),
                Paragraph(
                    f"<b>{L['invoice_date']}:</b> {_pdf_date(invoice_data.get('issue_date', invoice_data.get('invoice_date')))}<br/>"
                    f"<b>{L['due_date']}:</b> {_pdf_date(invoice_data.get('due_date', invoice_data.get('payment_due_date')))}<br/>"
                    f"<b>{L['status']}:</b> {_status_label(invoice_data.get('status'), lang)}",
                    styles["body"],
                ),
            ]
        ]
        info_table = Table(info_data, colWidths=[95 * mm, 85 * mm])
        info_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7FAFC")),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 6 * mm))

        items_header = [
            Paragraph(L["description"], styles["header"], max_width_mm=61),
            Paragraph(L["quantity"], styles["header"], max_width_mm=21),
            Paragraph(L["unit_price"], styles["header"], max_width_mm=40),
            Paragraph(L["line_total"], styles["header"], max_width_mm=40),
        ]
        items_rows = [items_header]

        def _number(value, default="0"):
            try:
                dec = Decimal(str(value if value is not None else default))
            except Exception as exc:
                raise ValueError("Invalid numeric value in PDF data.") from exc
            if not dec.is_finite():
                raise ValueError("Invalid non-finite numeric value in PDF data.")
            return dec

        for item in invoice_data.get("items", []):
            qty = _number(item.get("quantity", 1.0), "1.0")
            u_price = _money(item.get("unit_price", 0.0))
            provided_total = item.get("total_price", item.get("subtotal", None))
            tot_p = _money(provided_total) if provided_total is not None else (qty * u_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            items_rows.append([
                Paragraph(str(item.get("description", "")), styles["body"], max_width_mm=61),
                Paragraph(_pdf_number(qty, lang), styles["body"]),
                Paragraph(_pdf_money(u_price, lang), styles["body"], max_width_mm=40),
                Paragraph(_pdf_money(tot_p, lang), styles["body_bold"], max_width_mm=40),
            ])

        col_w = [65 * mm, 25 * mm, 45 * mm, 45 * mm]
        items_table = Table(items_rows, colWidths=col_w)
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C5282")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
        ]))
        story.append(items_table)
        story.append(Spacer(1, 6 * mm))

        subtotal = _money(invoice_data.get("subtotal", 0.0))
        tax_rate = _number(invoice_data.get("tax_rate", 0.0))
        tax_amt = _money(invoice_data.get("tax_amount", 0.0))
        total_amt = _money(invoice_data.get("total_amount", 0.0))
        paid_amt = _money(invoice_data.get("paid_amount", 0.0))
        rem_balance = _money(invoice_data.get("remaining_balance", 0.0))
        # The company's own tax name is printed as entered; the default "TVA" follows the document language.
        tax_name = invoice_data.get("tax_name") or company_profile.get("tax_name") or "TVA"
        tax_label = tax_name if tax_name != "TVA" else L["tax_default"]

        tot_data = [
            [Paragraph(L["subtotal"], styles["body"], max_width_mm=53), Paragraph(_pdf_money(subtotal, lang), styles["body_bold"], max_width_mm=31)],
            [Paragraph(f"{tax_label} ({_pdf_number(tax_rate, lang, 1)}%):", styles["body"], max_width_mm=53), Paragraph(_pdf_money(tax_amt, lang), styles["body_bold"], max_width_mm=31)],
            [Paragraph(f"<b>{L['total']}</b>", styles["body"], max_width_mm=53), Paragraph(f"<b>{_pdf_money(total_amt, lang)}</b>", styles["body_bold"], max_width_mm=31)],
            [Paragraph(L["paid"], styles["body"], max_width_mm=53), Paragraph(_pdf_money(paid_amt, lang), styles["body"], max_width_mm=31)],
            [Paragraph(f"<b>{L['balance']}:</b>", styles["body_bold"], max_width_mm=53), Paragraph(f"<b>{_pdf_money(rem_balance, lang)}</b>", styles["body_bold"], max_width_mm=31)],
        ]
        tot_table = Table(tot_data, colWidths=[55 * mm, 35 * mm], hAlign="RIGHT")
        tot_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EDF2F7")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 4),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#BEE3F8")),
        ]))
        story.append(tot_table)
        story.append(Spacer(1, 8 * mm))

        notice = (
            f"<i>{L['total_notice']} : "
            f"<b>{_pdf_money(total_amt, lang)}</b>.</i>"
        )
        story.append(Paragraph(notice, styles["body"]))
        story.append(Spacer(1, 10 * mm))

        sig_data = [
            [
                Paragraph(f"<b>{L['company_sign']}</b>", styles["body"]),
                Paragraph(f"<b>{L['customer_sign']}</b>", styles["body"]),
            ],
            [
                _signature_line(styles, lang),
                _signature_line(styles, lang),
            ],
        ]
        sig_table = Table(sig_data, colWidths=[90 * mm, 90 * mm])
        story.append(sig_table)

        doc.build(story)
        logger.info(f"Invoice PDF generated: {output_path}")
        return output_path

    def generate_payment_receipt_pdf(
        self,
        payment_data: Dict[str, Any],
        company_profile: Dict[str, str],
        output_path: str,
    ) -> str:
        """Generates payment receipt PDF from dict."""
        doc = SimpleDocTemplate(output_path, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
        styles = self._get_styles()
        story = []
        lang = _document_language(payment_data, company_profile)
        _set_document_direction(lang)
        L = _doc_labels(lang)

        c_name = company_profile.get("company_name", "FRIGO MANAGER")
        c_addr = company_profile.get("company_address", "")
        c_phone = company_profile.get("company_phone", "")
        story.append(Paragraph(_company_header(c_name, _join_parts(c_addr, _labelled(L["phone"], c_phone))), styles["subtitle"]))
        story.append(Spacer(1, 4*mm))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#2B6CB0")))
        story.append(Spacer(1, 4*mm))

        p_num = payment_data.get("payment_number") or "REC-000"
        story.append(Paragraph(f"{L['payment_receipt']} #{p_num}", styles["title"]))
        story.append(Spacer(1, 6*mm))

        cust = payment_data.get("customer", {})
        cust_name = _or_dash(cust.get("name")) if isinstance(cust, dict) else _or_dash(cust)
        p_date = _pdf_date(payment_data.get("payment_date", date.today()))
        p_amt = _money(payment_data.get("amount", 0.0))
        p_method = payment_data.get("payment_method", "ESPECES")
        p_ref = _reference_text(payment_data, L)
        p_notes = payment_data.get("notes", "") or L["payment_note"]

        recu_data = [
            [Paragraph(f"<b>{L['customer']}:</b> {cust_name}", styles["body"]), Paragraph(f"<b>{L['payment_date']}:</b> {p_date}", styles["body"])],
            [Paragraph(f"<b>{L['method']}:</b> {_payment_method_label(p_method, lang)}", styles["body"]), Paragraph(f"<b>{L['reference']}:</b> {p_ref}", styles["body"])],
            [Paragraph(f"<b>{L['amount']}:</b>", styles["body"]), Paragraph(f"<b>{_pdf_money(p_amt, lang)}</b>", styles["body_bold"])],
            [Paragraph(f"<b>{L['notes']}:</b>", styles["body"]), Paragraph(f"{p_notes}", styles["body"])],
        ]
        t = Table(recu_data, colWidths=[90*mm, 90*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7FAFC")),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#C6F6D5")),
        ]))
        story.append(t)
        story.append(Spacer(1, 10*mm))

        story.append(Paragraph(f"<i>{L['amount']} : <b>{_pdf_money(p_amt, lang)}</b></i>", styles["body"]))
        story.append(Spacer(1, 12*mm))

        sig_data = [
            [Paragraph(f"<b>{L['cashier_sign']}</b>", styles["body"]), Paragraph(f"<b>{L['customer_receipt_sign']}</b>", styles["body"])],
            [_signature_line(styles, lang), _signature_line(styles, lang)],
        ]
        story.append(Table(sig_data, colWidths=[90*mm, 90*mm]))
        doc.build(story)
        return output_path

    # ==========================================
    # Bridge and Specialized Document Methods
    # ==========================================

    def generate_bon_reception(self, shipment: Any, output_path: str, company_info: Optional[Dict[str, Any]] = None) -> str:
        """Adapts shipment ORM object or dict and generates Bon d'Entrée."""
        company_info = company_info or {}
        items = []
        for i in getattr(shipment, "items", []):
            batch_num = i.batch.batch_number if getattr(i, "batch", None) else getattr(i, "batch_number", "")
            prod_name = i.product.name if getattr(i, "product", None) else getattr(i, "product_name", "")
            chamb_code = i.chamber.code if getattr(i, "chamber", None) else getattr(i, "chamber_code", "")
            items.append({
                "batch_number": batch_num,
                "product_name": prod_name,
                "chamber_code": chamb_code,
                "box_count": getattr(i, "box_count", 0),
                "weight_kg": getattr(i, "weight_kg", 0.0),
                "freinte_percentage": getattr(i, "freinte_percentage", 0.0),
            })

        cust_name = shipment.customer.name if getattr(shipment, "customer", None) else getattr(shipment, "customer_name", "")
        data = {
            "shipment_number": getattr(shipment, "shipment_number", None),
            "customer_name": cust_name,
            "shipment_date": str(getattr(shipment, "shipment_date", date.today())),
            "driver_name": getattr(shipment, "driver_name", None),
            "vehicle_plate": getattr(shipment, "vehicle_plate", None),
            "total_weight_kg": getattr(shipment, "total_weight_kg", 0.0),
            "total_box_count": getattr(shipment, "total_box_count", 0),
            "items": items,
        }
        return self.generate_entry_receipt_pdf(data, company_info, output_path)

    def generate_bon_sortie(self, shipment: Any, output_path: str, company_info: Optional[Dict[str, Any]] = None) -> str:
        """Adapts shipment ORM object or dict and generates Bon de Sortie."""
        company_info = company_info or {}
        items = []
        for i in getattr(shipment, "items", []):
            batch_num = i.batch.batch_number if getattr(i, "batch", None) else getattr(i, "batch_number", "N/A")
            prod_name = i.product.name if getattr(i, "product", None) else getattr(i, "product_name", "")
            items.append({
                "batch_number": batch_num,
                "product_name": prod_name,
                "box_count": getattr(i, "box_count", 0),
                "weight_kg": getattr(i, "weight_kg", 0.0),
                "freinte_weight_kg": getattr(i, "freinte_weight_kg", 0.0),
                "net_weight_kg": getattr(i, "net_weight_kg", 0.0),
                "line_total": getattr(i, "line_total", 0.0),
            })

        cust_name = shipment.customer.name if getattr(shipment, "customer", None) else getattr(shipment, "customer_name", "N/A")
        data = {
            "shipment_number": getattr(shipment, "shipment_number", "N/A"),
            "customer_name": cust_name,
            "shipment_date": str(getattr(shipment, "shipment_date", date.today())),
            "driver_name": getattr(shipment, "driver_name", "N/A"),
            "vehicle_plate": getattr(shipment, "vehicle_plate", "N/A"),
            "duration_days": getattr(shipment, "duration_days", 0),
            "total_weight_kg": getattr(shipment, "total_weight_kg", 0.0),
            "total_box_count": getattr(shipment, "total_box_count", 0),
            "calculated_fee": getattr(shipment, "calculated_fee", 0.0),
            "freinte_kg": getattr(shipment, "freinte_kg", 0.0),
            "net_weight_kg": getattr(shipment, "net_weight_kg", 0.0),
            "items": items,
        }
        return self.generate_exit_receipt_pdf(data, company_info, output_path)

    def generate_invoice(self, invoice: Any, output_path: str, company_info: Optional[Dict[str, Any]] = None) -> str:
        """Adapts invoice ORM or dict to invoice PDF generator."""
        company_info = company_info or {}
        if hasattr(invoice, "to_dict"):
            data = invoice.to_dict()
            if getattr(invoice, "customer", None):
                data["customer"] = invoice.customer.to_dict() if hasattr(invoice.customer, "to_dict") else {"name": str(invoice.customer.name)}
            if getattr(invoice, "items", None):
                data["items"] = [it.to_dict() if hasattr(it, "to_dict") else {"description": getattr(it, "description", ""), "quantity": getattr(it, "quantity", 1), "unit_price": getattr(it, "unit_price", 0), "total_price": getattr(it, "total_price", 0)} for it in invoice.items]
        elif isinstance(invoice, dict):
            data = invoice
        else:
            data = {
                "invoice_number": getattr(invoice, "invoice_number", "FAC-000"),
                "issue_date": str(getattr(invoice, "issue_date", getattr(invoice, "invoice_date", date.today()))),
                "due_date": _or_dash(getattr(invoice, "due_date", getattr(invoice, "payment_due_date", None))),
                "status": getattr(invoice, "status", "ISSUED"),
                "subtotal": getattr(invoice, "subtotal", 0.0),
                "tax_rate": getattr(invoice, "tax_rate", 0.0),
                "tax_amount": getattr(invoice, "tax_amount", 0.0),
                "total_amount": getattr(invoice, "total_amount", 0.0),
                "paid_amount": getattr(invoice, "paid_amount", 0.0),
                "remaining_balance": getattr(invoice, "remaining_balance", 0.0),
                "customer": {
                    "name": invoice.customer.name if getattr(invoice, "customer", None) else "Client",
                    "company": invoice.customer.company if getattr(invoice, "customer", None) else "",
                    "tax_identifier": invoice.customer.tax_identifier if getattr(invoice, "customer", None) else getattr(invoice, "nif", ""),
                    "address": invoice.customer.address if getattr(invoice, "customer", None) else "",
                    "phone": invoice.customer.phone if getattr(invoice, "customer", None) else "",
                },
                "items": [
                    {
                        "description": getattr(it, "description", ""),
                        "quantity": getattr(it, "quantity", 1.0),
                        "unit_price": getattr(it, "unit_price", 0.0),
                        "total_price": getattr(it, "total_price", getattr(it, "subtotal", 0.0)),
                    }
                    for it in getattr(invoice, "items", [])
                ],
            }
        return self.generate_invoice_pdf(data, company_info, output_path)

    def generate_recu_paiement(self, payment: Any, output_path: str, company_info: Optional[Dict[str, Any]] = None) -> str:
        """Generates Bon de Paiement / Reçu de versement client."""
        company_info = company_info or {}
        if hasattr(payment, "to_dict"):
            data = payment.to_dict()
            if getattr(payment, "customer", None) and hasattr(payment.customer, "to_dict"):
                data["customer"] = payment.customer.to_dict()
            elif getattr(payment, "customer", None):
                c = payment.customer
                data["customer"] = {"name": getattr(c, "name", ""), "phone": getattr(c, "phone", "")}
        elif isinstance(payment, dict):
            data = payment
        else:
            c = getattr(payment, "customer", None)
            data = {
                "payment_number": getattr(payment, "payment_number", None),
                "payment_date": str(getattr(payment, "payment_date", date.today())),
                "amount": getattr(payment, "amount", 0.0),
                "payment_method": getattr(payment, "payment_method", "ESPECES"),
                "reference_number": getattr(payment, "reference_number", getattr(payment, "reference", "")),
                "notes": getattr(payment, "notes", ""),
                "customer": {
                    "name": getattr(c, "name", "Client") if c else "Client",
                    "phone": getattr(c, "phone", "") if c else "",
                },
            }
        return self.generate_payment_receipt_pdf(data, company_info, output_path)

    def generate_stock_inventory(self, batches: List[Any], output_path: str, company_info: Optional[Dict[str, Any]] = None) -> str:
        """Generates detailed Stock Inventory Report PDF."""
        company_info = company_info or {}
        doc = SimpleDocTemplate(output_path, pagesize=A4, leftMargin=10*mm, rightMargin=10*mm, topMargin=10*mm, bottomMargin=10*mm)
        styles = self._get_styles()
        story = []

        c_name = company_info.get("company_name", "FRIGO MANAGER")
        story.append(Paragraph(f"<b>{c_name}</b> - ÉTAT DES STOCKS EN CHAMBRE FROIDE", styles["title"]))
        story.append(Paragraph(f"Date d'inventaire: {_pdf_date(date.today())}", styles["subtitle"]))
        story.append(Spacer(1, 4*mm))

        headers = [
            Paragraph("N° Lot", styles["header"]),
            Paragraph("Client", styles["header"]),
            Paragraph("Produit", styles["header"]),
            Paragraph("Chambre", styles["header"]),
            Paragraph("Caisses", styles["header"]),
            Paragraph("Poids Rest. (kg)", styles["header"]),
            Paragraph("Date Entrée", styles["header"]),
        ]
        rows = [headers]
        tot_boxes = 0
        tot_weight = Decimal("0.00")

        for b in batches:
            c_name_b = b.customer.name if getattr(b, "customer", None) else getattr(b, "customer_name", "")
            p_name_b = b.product.name if getattr(b, "product", None) else getattr(b, "product_name", "")
            ch_code_b = b.chamber.code if getattr(b, "chamber", None) else getattr(b, "chamber_code", "")
            boxes = getattr(b, "remaining_box_count", getattr(b, "quantity_boxes", 0))
            wt = getattr(b, "remaining_weight_kg", getattr(b, "current_weight_kg", 0.0))
            tot_boxes += int(boxes)
            tot_weight += Decimal(str(wt or 0))
            rows.append([
                Paragraph(str(getattr(b, "batch_number", getattr(b, "batchNumber", ""))), styles["body"]),
                Paragraph(str(c_name_b), styles["body"]),
                Paragraph(str(p_name_b), styles["body"]),
                Paragraph(str(ch_code_b), styles["body"]),
                Paragraph(str(boxes), styles["body"]),
                Paragraph(format_weight(wt), styles["body_bold"]),
                Paragraph(str(getattr(b, "entry_date", getattr(b, "entryDate", ""))), styles["body"]),
            ])

        rows.append([
            Paragraph("<b>TOTAL GLOBAL</b>", styles["body_bold"]),
            Paragraph("", styles["body"]),
            Paragraph("", styles["body"]),
            Paragraph("", styles["body"]),
            Paragraph(f"<b>{tot_boxes}</b>", styles["body_bold"]),
            Paragraph(f"<b>{format_weight(tot_weight)}</b>", styles["body_bold"]),
            Paragraph("", styles["body"]),
        ])

        col_w = [25*mm, 40*mm, 35*mm, 20*mm, 20*mm, 30*mm, 20*mm]
        t = Table(rows, colWidths=col_w)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B6CB0")),
            ("PADDING", (0, 0), (-1, -1), 4),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#EDF2F7")),
        ]))
        story.append(t)
        doc.build(story)
        return output_path

    def generate_customer_balances(self, customers: List[Any], output_path: str, company_info: Optional[Dict[str, Any]] = None) -> str:
        """Generates Accounts Receivable / Balances Clients PDF."""
        company_info = company_info or {}
        doc = SimpleDocTemplate(output_path, pagesize=A4, leftMargin=12*mm, rightMargin=12*mm, topMargin=12*mm, bottomMargin=12*mm)
        styles = self._get_styles()
        story = []

        c_name = company_info.get("company_name", "FRIGO MANAGER")
        story.append(Paragraph(f"<b>{c_name}</b> - ÉTAT DES CRÉANCES & BALANCES CLIENTS", styles["title"]))
        story.append(Paragraph(f"Édité le : {_pdf_date(date.today())}", styles["subtitle"]))
        story.append(Spacer(1, 4*mm))

        headers = [
            Paragraph("Code/ID", styles["header"]),
            Paragraph("Nom du Client", styles["header"]),
            Paragraph("Société", styles["header"]),
            Paragraph("Téléphone", styles["header"]),
            Paragraph(f"Solde Dû ({_currency_code(company_info)})", styles["header"]),
        ]
        rows = [headers]
        tot_balance = Decimal("0.00")

        for c in customers:
            bal = Decimal(str(getattr(c, "balance", 0.0) or 0.0))
            tot_balance += bal
            rows.append([
                Paragraph(str(getattr(c, "id", "")), styles["body"]),
                Paragraph(str(getattr(c, "name", "")), styles["body_bold"]),
                Paragraph(str(getattr(c, "company", "") or "-"), styles["body"]),
                Paragraph(str(getattr(c, "phone", "") or "-"), styles["body"]),
                Paragraph(format_currency(bal), styles["body_bold"]),
            ])

        rows.append([
            Paragraph("<b>TOTAL DES CRÉANCES</b>", styles["body_bold"]),
            Paragraph("", styles["body"]),
            Paragraph("", styles["body"]),
            Paragraph("", styles["body"]),
            Paragraph(f"<b>{format_currency(tot_balance)}</b>", styles["body_bold"]),
        ])

        col_w = [20*mm, 55*mm, 45*mm, 30*mm, 35*mm]
        t = Table(rows, colWidths=col_w)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C5282")),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#FEEBC8")),
        ]))
        story.append(t)
        doc.build(story)
        return output_path

    def generate_financial_statement(self, summary: Any, output_path: str, company_info: Optional[Dict[str, Any]] = None) -> str:
        """Generates Financial Summary & Net Profit Statement PDF."""
        company_info = company_info or {}
        doc = SimpleDocTemplate(output_path, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
        styles = self._get_styles()
        story = []

        c_name = company_info.get("company_name", "FRIGO MANAGER")
        story.append(Paragraph(f"<b>{c_name}</b><br/>BILAN FINANCIER & RÉSULTAT D'EXPLOITATION", styles["title"]))
        story.append(Paragraph(f"Période au : {_pdf_date(date.today())}", styles["subtitle"]))
        story.append(Spacer(1, 6*mm))

        if hasattr(summary, "to_dict"):
            s_dict = summary.to_dict()
        elif isinstance(summary, dict):
            s_dict = summary
        else:
            s_dict = {}

        rev_raw = s_dict.get("total_invoiced_revenue", s_dict.get("total_revenue", getattr(summary, "total_invoiced_revenue", getattr(summary, "total_invoiced", Decimal("0.00")))))
        coll_raw = s_dict.get("total_collected_payments", s_dict.get("total_collected", getattr(summary, "total_collected_payments", getattr(summary, "total_collected", Decimal("0.00")))))
        uncoll_raw = s_dict.get("total_outstanding_receivables", s_dict.get("total_uncollected", getattr(summary, "total_outstanding_receivables", getattr(summary, "total_receivables", Decimal("0.00")))))
        exp_raw = s_dict.get("total_expenses", getattr(summary, "total_expenses", Decimal("0.00")))
        sal_raw = s_dict.get("total_salaries_paid", s_dict.get("total_salaries", getattr(summary, "total_salaries_paid", getattr(summary, "total_salaries", Decimal("0.00")))))
        net_raw = s_dict.get("net_profit", getattr(summary, "net_profit", None))
        rev = _money(rev_raw)
        coll = _money(coll_raw)
        uncoll = _money(uncoll_raw)
        exp = _money(exp_raw)
        sal = _money(sal_raw)
        net = _money(net_raw if net_raw is not None else (coll - exp - sal))

        data = [
            [Paragraph("<b>Rubrique Financière</b>", styles["header"]), Paragraph(f"<b>Montant ({_currency_code(company_info)})</b>", styles["header"])],
            [Paragraph("Chiffre d'Affaires Facturé (CA)", styles["body"]), Paragraph(format_currency(rev), styles["body"])],
            [Paragraph("Total Recouvré (Encaissements réels)", styles["body_bold"]), Paragraph(format_currency(coll), styles["body_bold"])],
            [Paragraph("Créances Clients en Attente", styles["body"]), Paragraph(format_currency(uncoll), styles["body"])],
            [Paragraph("Dépenses Opérationnelles (Charges Frigo/Élec/etc.)", styles["body"]), Paragraph(format_currency(exp), styles["body"])],
            [Paragraph("Masse Salariale Versée (Main d'œuvre & Avances)", styles["body"]), Paragraph(format_currency(sal), styles["body"])],
            [Paragraph("<b>RÉSULTAT NET RÉEL (Bénéfice Net)</b>", styles["body_bold"]), Paragraph(f"<b>{format_currency(net)}</b>", styles["body_bold"])],
        ]

        t = Table(data, colWidths=[110*mm, 70*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A365D")),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#C6F6D5") if net >= 0 else colors.HexColor("#FED7D7")),
        ]))
        story.append(t)
        doc.build(story)
        return output_path

    def generate_salary_slip(self, payment_or_worker_data: Dict[str, Any], output_path: str, company_info: Optional[Dict[str, Any]] = None) -> str:
        """Generates Bulletins de Paie / Fiche de Paie & Reçu d'avance (Salary Slip)."""
        company_info = company_info or {}
        doc = SimpleDocTemplate(output_path, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
        styles = self._get_styles()
        story = []

        c_name = company_info.get("company_name", "FRIGO MANAGER")
        c_addr = company_info.get("company_address", "Algérie")
        story.append(Paragraph(f"<b>{c_name}</b><br/>{c_addr}", styles["subtitle"]))
        story.append(Spacer(1, 4*mm))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#2B6CB0")))
        story.append(Spacer(1, 4*mm))

        is_adv = payment_or_worker_data.get("is_advance", False)
        title_text = "REÇU D'ACOMPTE / AVANCE SUR SALAIRE" if is_adv else "BULLETIN DE PAIE / REÇU DE SALAIRE"
        story.append(Paragraph(title_text, styles["title"]))
        story.append(Spacer(1, 6*mm))

        w_name = payment_or_worker_data.get("worker_name", "Employé")
        w_role = payment_or_worker_data.get("worker_role", "Ouvrier")
        p_date = payment_or_worker_data.get("payment_date", str(date.today()))
        amt = _money(payment_or_worker_data.get("amount", 0.0))
        debt = _money(payment_or_worker_data.get("remaining_debt", payment_or_worker_data.get("worker_debt", 0.0)))
        freq = payment_or_worker_data.get("payment_frequency", "MENSUEL")
        base = _money(payment_or_worker_data.get("base_salary", 0.0))

        info = [
            [Paragraph(f"<b>Nom de l'Employé:</b> {w_name}", styles["body"]), Paragraph(f"<b>Date de Versement:</b> {p_date}", styles["body"])],
            [Paragraph(f"<b>Poste / Fonction:</b> {w_role}", styles["body"]), Paragraph(f"<b>Type de Versement:</b> {'Avance / Acompte' if is_adv else 'Salaire régulier'}", styles["body"])],
            [Paragraph(f"<b>Salaire de Base ({freq}):</b> {format_currency(base)}", styles["body"]), Paragraph(f"<b>Dettes/Avances Cumulées:</b> {format_currency(debt)}", styles["body"])],
            [Paragraph("<b>MONTANT VERSÉ:</b>", styles["body_bold"]), Paragraph(f"<b>{format_currency(amt)}</b>", styles["body_bold"])],
        ]

        t = Table(info, colWidths=[90*mm, 90*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7FAFC")),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0, 3), (-1, 3), colors.HexColor("#C6F6D5")),
        ]))
        story.append(t)
        story.append(Spacer(1, 10*mm))

        story.append(Paragraph(f"<i>Arrêté le présent versement à la somme de : <b>{amt:,.2f} {_currency_code(company_info)}</b></i>", styles["body"]))
        story.append(Spacer(1, 15*mm))

        sig_data = [
            [Paragraph("<b>Signature de l'Employeur / Gérant</b>", styles["body"]), Paragraph("<b>Émargement du Salarié</b>", styles["body"])],
            [Paragraph("<br/><br/><br/>___________________________", styles["body"]), Paragraph("<br/><br/><br/>___________________________", styles["body"])],
        ]
        story.append(Table(sig_data, colWidths=[90*mm, 90*mm]))
        doc.build(story)
        return output_path
