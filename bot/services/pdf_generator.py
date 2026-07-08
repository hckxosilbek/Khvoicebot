from __future__ import annotations
import hashlib
# Istalgan joyda ishlatiladigan md5 funksiyasini usedforsecurity argumentidan tozalaymiz
orig_md5 = hashlib.md5
def patched_md5(*args, **kwargs):
    kwargs.pop('usedforsecurity', None)
    return orig_md5(*args, **kwargs)
hashlib.md5 = patched_md5
"""Professional PDF document generator using ReportLab."""

import io
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from bot.config import config

# Color palette
PRIMARY_COLOR = HexColor("#0f3460")
SECONDARY_COLOR = HexColor("#16213e")
ACCENT_COLOR = HexColor("#e94560")
TEXT_COLOR = HexColor("#2c3e50")
LIGHT_TEXT = HexColor("#7f8c8d")
LINE_COLOR = HexColor("#bdc3c7")


def _register_fonts() -> bool:
    """Register DejaVuSans fonts for Cyrillic support. Returns True if fonts found."""
    fonts_dir = config.fonts_dir
    font_regular = fonts_dir / "DejaVuSans.ttf"
    font_bold = fonts_dir / "DejaVuSans-Bold.ttf"

    registered = False
    try:
        if font_regular.exists():
            pdfmetrics.registerFont(TTFont("DejaVu", str(font_regular)))
            registered = True
        if font_bold.exists():
            pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(font_bold)))
    except Exception:
        pass

    return registered


def _get_styles(has_custom_font: bool) -> dict:
    """Create paragraph styles for the document."""
    font_name = "DejaVu" if has_custom_font else "Helvetica"
    font_bold = "DejaVu-Bold" if has_custom_font else "Helvetica-Bold"

    return {
        "title": ParagraphStyle(
            "PDFTitle",
            fontName=font_bold,
            fontSize=26,
            textColor=HexColor("#ffffff"),
            alignment=TA_CENTER,
            spaceAfter=15,
            leading=32,
        ),
        "subtitle": ParagraphStyle(
            "PDFSubtitle",
            fontName=font_name,
            fontSize=12,
            textColor=HexColor("#bdc3c7"),
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "heading": ParagraphStyle(
            "PDFHeading",
            fontName=font_bold,
            fontSize=14,
            textColor=PRIMARY_COLOR,
            spaceBefore=18,
            spaceAfter=8,
            leading=18,
        ),
        "body": ParagraphStyle(
            "PDFBody",
            fontName=font_name,
            fontSize=11,
            textColor=TEXT_COLOR,
            alignment=TA_JUSTIFY,
            spaceAfter=10,
            leading=16,
            firstLineIndent=15,
        ),
        "meta": ParagraphStyle(
            "PDFMeta",
            fontName=font_name,
            fontSize=9,
            textColor=LIGHT_TEXT,
            alignment=TA_CENTER,
            spaceAfter=5,
        ),
    }


def _draw_cover_page(canvas, doc):
    """Draw cover page with dark header band and decorative elements."""
    width, height = A4
    canvas.saveState()

    # Top dark band
    band_height = 220
    canvas.setFillColor(SECONDARY_COLOR)
    canvas.rect(0, height - band_height, width, band_height, fill=1, stroke=0)

    # Accent stripe below band
    canvas.setFillColor(ACCENT_COLOR)
    canvas.rect(0, height - band_height - 4, width, 4, fill=1, stroke=0)

    # Decorative circles
    canvas.setFillColor(HexColor("#1a2a4a"))
    canvas.circle(width - 50, height - 50, 30, fill=1, stroke=0)
    canvas.circle(60, height - 180, 20, fill=1, stroke=0)

    # Bottom line
    canvas.setStrokeColor(LINE_COLOR)
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 3 * cm, width - 2 * cm, 3 * cm)

    # Footer copyright
    try:
        canvas.setFont("DejaVu", 8)
    except KeyError:
        canvas.setFont("Helvetica", 8)
    canvas.setFillColor(LIGHT_TEXT)
    canvas.drawCentredString(
        width / 2,
        2 * cm,
        f"Voice-to-Text AI System © {datetime.now().year}",
    )

    canvas.restoreState()


def _draw_content_page(canvas, doc):
    """Draw header line and page number on content pages."""
    width, height = A4
    canvas.saveState()

    # Header line
    canvas.setStrokeColor(PRIMARY_COLOR)
    canvas.setLineWidth(1.5)
    canvas.line(2 * cm, height - 1.8 * cm, width - 2 * cm, height - 1.8 * cm)

    # Header text
    try:
        canvas.setFont("DejaVu", 8)
    except KeyError:
        canvas.setFont("Helvetica", 8)
    canvas.setFillColor(PRIMARY_COLOR)
    canvas.drawString(2 * cm, height - 1.5 * cm, "Transkripsiya hujjati")

    # Footer line
    canvas.setStrokeColor(LINE_COLOR)
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 2 * cm, width - 2 * cm, 2 * cm)

    # Page number
    page_num = canvas.getPageNumber()
    canvas.setFillColor(LIGHT_TEXT)
    canvas.drawRightString(
        width - 2 * cm, 1.3 * cm, f"— {page_num} —"
    )

    # Date
    canvas.drawString(2 * cm, 1.3 * cm, datetime.now().strftime("%d.%m.%Y"))

    canvas.restoreState()


def generate_pdf(
    text: str,
    title: str = "Transkripsiya",
    author: str = "",
    duration_str: str = "",
) -> bytes:
    """Generate a professional PDF document from transcription text.

    Args:
        text: The transcription text
        title: Document title
        author: Author/user name
        duration_str: Audio duration string

    Returns:
        PDF content as bytes
    """
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2.5 * cm,
        rightMargin=2.5 * cm,
        topMargin=2.5 * cm,
        bottomMargin=3 * cm,
    )

    has_font = _register_fonts()
    styles = _get_styles(has_font)

    story = []

    # === COVER PAGE ===
    story.append(Spacer(1, 4 * cm))
    story.append(Paragraph(title, styles["title"]))
    story.append(Spacer(1, 0.5 * cm))

    if author:
        story.append(
            Paragraph(f"Foydalanuvchi: {author}", styles["subtitle"])
        )

    date_str = datetime.now().strftime("%d %B %Y, %H:%M")
    story.append(Paragraph(f"Sana: {date_str}", styles["subtitle"]))

    if duration_str:
        story.append(
            Paragraph(f"Davomiyligi: {duration_str}", styles["subtitle"])
        )

    story.append(Spacer(1, 2 * cm))
    story.append(
        Paragraph(
            "Ushbu hujjat audio fayldan sun'iy intellekt yordamida "
            "avtomatik ravishda yaratilgan transkripsiya hisoblanadi.",
            styles["meta"],
        )
    )

    story.append(PageBreak())

    # === CONTENT PAGES ===
    story.append(Paragraph("Transkripsiya matni", styles["heading"]))
    story.append(Spacer(1, 0.3 * cm))

    # Split text into paragraphs and render
    paragraphs = text.split("\n")
    for para in paragraphs:
        para = para.strip()
        if not para:
            story.append(Spacer(1, 0.3 * cm))
            continue

        # Escape HTML entities for ReportLab
        para = para.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        story.append(Paragraph(para, styles["body"]))

    # Build the PDF
    doc.build(
        story,
        onFirstPage=_draw_cover_page,
        onLaterPages=_draw_content_page,
    )

    return buffer.getvalue()
