# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Receipts as PDF pages, each with a header strip naming its expense.

The strip is added ABOVE the page: the page grows by its height. Odoo's
``add_banner`` prints a diagonal band over the corner instead, which on a
receipt filling the whole picture covers the seller or the total.
"""
import io
from xml.sax.saxutils import escape

from PIL import Image, ImageOps, ImageSequence, UnidentifiedImageError
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from odoo.tools.misc import file_path
from odoo.tools.pdf import PdfFileReader, PdfFileWriter, generic

# The PDF standard fonts have no č, ľ, ť, ř, and neither has the Lato in
# web/static/fonts: this is the font Odoo ships that has them (regular only).
FONT, FONT_FILE = "CsskNotoSans", "web/static/fonts/sign/NotoSans-Reg.ttf"
MARGIN = 14
# 200 dpi on A4: a phone picture is several times that, for nothing.
MAX_PIXELS = 2400


class UnsupportedFile(Exception):
    """The file is neither a PDF nor a picture Pillow reads."""


def _register_fonts():
    if FONT not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(FONT, file_path(FONT_FILE)))


def receipt_pdf(raw, mimetype, page_header):
    """The file as PDF bytes; ``page_header(page, pages)`` -> ``(title, details)``."""
    if (mimetype or "").startswith("application/pdf") or raw[:5] == b"%PDF-":
        return _with_headers(raw, page_header)
    try:
        return _with_headers(_picture_pdf(raw), page_header)
    except UnidentifiedImageError as error:
        raise UnsupportedFile from error


def _picture_pdf(raw):
    """One page per picture, turned the way the camera was held."""
    output = io.BytesIO()
    pdf = canvas.Canvas(output)
    with Image.open(io.BytesIO(raw)) as source:
        # A scanner's TIFF holds one frame per page; an animation is one picture.
        frames = ImageSequence.Iterator(source) if source.format == "TIFF" else [source]
        for frame in frames:
            picture = ImageOps.exif_transpose(frame)
            picture.thumbnail((MAX_PIXELS, MAX_PIXELS))
            if picture.mode in ("RGBA", "LA", "PA") or "transparency" in picture.info:
                picture = picture.convert("RGBA")
                paper = Image.new("RGBA", picture.size, "white")
                picture = Image.alpha_composite(paper, picture)
            jpeg = io.BytesIO()
            picture.convert("RGB").save(jpeg, format="JPEG", quality=85)
            width, height = A4 if picture.height >= picture.width else A4[::-1]
            height -= 45  # about the header, so the sheet stays close to A4
            scale = min((width - 2 * MARGIN) / picture.width, (height - 2 * MARGIN) / picture.height)
            drawn = picture.width * scale, picture.height * scale
            pdf.setPageSize((width, height))
            pdf.drawImage(
                ImageReader(jpeg), (width - drawn[0]) / 2, height - MARGIN - drawn[1], *drawn)
            pdf.showPage()
    pdf.save()
    return output.getvalue()


def _with_headers(raw, page_header):
    try:
        return _add_headers(raw, page_header, keep_annotations=True)
    except Exception:  # noqa: BLE001
        # Annotations carry stamps and visible signatures, so they are kept,
        # but broken ones are the usual reason a page cannot be rewritten.
        return _add_headers(raw, page_header, keep_annotations=False)


def _add_headers(raw, page_header, keep_annotations):
    reader = PdfFileReader(io.BytesIO(raw), strict=False)
    if reader.isEncrypted:
        # Protected against changes only: opens with an empty password.
        reader.decrypt("")
    writer = PdfFileWriter()
    pages = reader.getNumPages()
    if not pages:
        raise ValueError("The PDF has no page.")
    for number in range(pages):
        page = reader.getPage(number)
        if not keep_annotations and "/Annots" in page:
            del page["/Annots"]
        _add_header(page, *page_header(number + 1, pages))
        writer.addPage(page)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def _add_header(page, title, details):
    x0, y0, x1, y1 = _visible_box(page)
    rotation = int(page.get("/Rotate") or 0) % 360
    width = y1 - y0 if rotation in (90, 270) else x1 - x0
    # A scan can be a page of 2480 points; its header must not be 9 of them.
    zoom = max(width / A4[0], 1.0)
    lines = _header_lines(title, details, width - 2 * MARGIN * zoom, zoom)
    strip = sum(size * 1.3 for size, _text in lines) + 12 * zoom

    # The side of the page that is shown on top, and the way its text runs.
    if rotation == 90:
        origin, angle, box = (x0, y0), 90, (x0 - strip, y0, x1, y1)
    elif rotation == 180:
        origin, angle, box = (x1, y0), 180, (x0, y0 - strip, x1, y1)
    elif rotation == 270:
        origin, angle, box = (x1, y1), -90, (x0, y0, x1 + strip, y1)
    else:
        origin, angle, box = (x0, y1), 0, (x0, y0, x1, y1 + strip)

    packet = io.BytesIO()
    pdf = canvas.Canvas(packet)
    pdf.translate(*origin)
    pdf.rotate(angle)
    pdf.setFillColor(colors.white)
    pdf.rect(0, 0, width, strip, stroke=0, fill=1)
    pdf.setFillColor(colors.black)
    baseline = strip - 5 * zoom
    for size, text in lines:
        baseline -= size * 1.3
        pdf.setFont(FONT, size)
        pdf.drawString(MARGIN * zoom, baseline + size * 0.3, text)
    pdf.setStrokeColor(colors.grey)
    pdf.setLineWidth(0.5 * zoom)
    pdf.line(0, 0.5 * zoom, width, 0.5 * zoom)
    pdf.save()
    header = PdfFileReader(packet, strict=False).getPage(0)
    # The merge clips to the box of the merged page.
    for target in (header, page):
        for name in ("/TrimBox", "/BleedBox", "/ArtBox"):
            if name in target:
                del target[name]
        for name in ("/MediaBox", "/CropBox"):
            target[generic.NameObject(name)] = generic.ArrayObject(
                generic.FloatObject(round(value, 3)) for value in box)
    page.mergePage(header)


def _visible_box(page):
    """The part of the page a reader shows: the crop box within the sheet."""
    def corners(name):
        xa, ya, xb, yb = (float(value) for value in page[name])
        return min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)

    media = corners("/MediaBox")
    if "/CropBox" not in page:
        return media
    crop = corners("/CropBox")
    box = (max(media[0], crop[0]), max(media[1], crop[1]),
           min(media[2], crop[2]), min(media[3], crop[3]))
    return box if box[0] < box[2] and box[1] < box[3] else media


def _header_lines(title, details, width, zoom):
    _register_fonts()
    lines = []
    for text, size in ((title, 12 * zoom), (details, 8 * zoom)):
        for line in simpleSplit(" ".join(text.split()), FONT, size, width):
            # simpleSplit breaks at spaces only; a file name may have none.
            while len(line) > 1 and pdfmetrics.stringWidth(line, FONT, size) > width:
                cut = len(line) - 1
                while cut > 1 and pdfmetrics.stringWidth(line[:cut], FONT, size) > width:
                    cut -= 1
                lines.append((size, line[:cut]))
                line = line[cut:]
            lines.append((size, line))
    return lines


def notice_pdf(title, rows):
    """A page listing ``(expense, reason)`` for what the file does not hold."""
    _register_fonts()
    output = io.BytesIO()
    heading = ParagraphStyle("heading", fontName=FONT, fontSize=15, leading=20)
    name = ParagraphStyle("name", fontName=FONT, fontSize=10, leading=14, keepWithNext=1)
    reason = ParagraphStyle("reason", fontName=FONT, fontSize=9, leading=13, spaceAfter=9, leftIndent=12)
    story = [Paragraph(escape(title), heading), Spacer(1, 12)]
    for expense, problem in rows:
        story += [Paragraph(escape(expense), name), Paragraph(escape(problem), reason)]
    SimpleDocTemplate(output, pagesize=A4, title=title).build(story)
    return output


def concatenate(documents):
    writer = PdfFileWriter()
    for document in documents:
        reader = PdfFileReader(io.BytesIO(document), strict=False)
        for number in range(reader.getNumPages()):
            writer.addPage(reader.getPage(number))
    output = io.BytesIO()
    writer.write(output)
    return output
