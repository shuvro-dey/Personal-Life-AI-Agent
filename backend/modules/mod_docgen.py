"""Professional document generator — Word (.docx) and PDF, stdlib only.

Used by the AI Assistant: an AI answer that is a document (paragraph,
assignment, essay, ...) is returned with two download buttons, Word and
PDF. The document dict model both sides use:

    {"title": str, "lang": "en" | "bn",
     "blocks": [{"kind": "h", "text": "..."} |
                {"kind": "p", "text": "..."}]}

ENGLISH ONLY for now (Shuvro, 2026-12-04 18:49): everything is built
and verified in English. pdf_bytes() still raises ValueError
("bengali-print") for a Bengali document as a safety net — the server
cannot shape Bengali in a hand-built PDF; that route (print view) is
deferred, not built tonight. docx_bytes() accepts Bengali text (Word
shapes it), but no Bengali document is produced tonight.

No third-party packages: .docx is a hand-built zip of XML, PDF is
hand-built raw PDF syntax with an xref table (pattern extended from
app/modules/mod_mail.py _bill_pdf_bytes).
"""

import io
import zipfile
from xml.sax.saxutils import escape as _xml_escape

__all__ = ["docx_bytes", "pdf_bytes"]


# ---------------------------------------------------------------- doc model

def _norm_doc(doc):
    if not isinstance(doc, dict):
        raise ValueError("doc must be a dict")
    title = (doc.get("title") or "").strip()
    if not title:
        raise ValueError("doc needs a title")
    lang = doc.get("lang") or "en"
    if lang not in ("en", "bn"):
        raise ValueError("lang must be 'en' or 'bn'")
    blocks = []
    for b in doc.get("blocks") or []:
        if not isinstance(b, dict):
            continue
        text = (b.get("text") or "").strip()
        if not text:
            continue
        kind = b.get("kind") or "p"
        blocks.append({"kind": "h" if kind == "h" else "p", "text": text})
    if not blocks:
        raise ValueError("doc needs at least one block")
    return {"title": title, "lang": lang, "blocks": blocks}


def _esc_xml(s):
    return _xml_escape(s or "")


# ---------------------------------------------------------------- .docx

_DOCX_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>"""

_DOCX_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>"""

_DOCX_STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:jc w:val="center"/><w:spacing w:before="0" w:after="240"/><w:keepNext/></w:pPr><w:rPr><w:b/><w:sz w:val="52"/><w:szCs w:val="52"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="360" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr></w:style></w:styles>"""


def _docx_paragraph(text, style=None, justify=False):
    ppr = ""
    if style:
        ppr += '<w:pStyle w:val="%s"/>' % style
    if justify:
        ppr += '<w:jc w:val="both"/>'
    if ppr:
        ppr = "<w:pPr>%s</w:pPr>" % ppr
    return ("<w:p>%s<w:r><w:t xml:space=\"preserve\">%s</w:t></w:r></w:p>"
            % (ppr, _esc_xml(text)))


def docx_bytes(doc):
    """Build a valid .docx (hand-built zip + XML, stdlib only).

    Works for English and Bengali Unicode. Title is large and centred,
    "h" blocks are Heading 1, "p" blocks are justified body paragraphs.
    """
    d = _norm_doc(doc)
    parts = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">',
             "<w:body>"]
    parts.append(_docx_paragraph(d["title"], style="Title"))
    for b in d["blocks"]:
        if b["kind"] == "h":
            parts.append(_docx_paragraph(b["text"], style="Heading1"))
        else:
            parts.append(_docx_paragraph(b["text"], justify=True))
    parts.append("<w:sectPr><w:pgSz w:w=\"12240\" w:h=\"15840\"/>"
                 "<w:pgMar w:top=\"1440\" w:right=\"1440\" w:bottom=\"1440\" "
                 "w:left=\"1440\" w:header=\"720\" w:footer=\"720\" "
                 "w:gutter=\"0\"/></w:sectPr>")
    parts.append("</w:body></w:document>")
    document_xml = "".join(parts)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _DOCX_CONTENT_TYPES)
        z.writestr("_rels/.rels", _DOCX_RELS)
        z.writestr("word/document.xml", document_xml)
        z.writestr("word/styles.xml", _DOCX_STYLES)
    return buf.getvalue()


# ---------------------------------------------------------------- PDF (EN only)

# Approximate Helvetica character widths (fractions of 1 em), close to the
# real AFM metrics — used only to word-wrap; a slightly conservative
# estimate means lines wrap a little early, never overflow the margin.
_NARROW = set("ijl.,'!|:;()[]{}") | set("ft")
_WIDE = set("mwMW")
_CAPS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def _char_w(ch, bold):
    if ch == " ":
        return 0.278
    if ch in _NARROW:
        return 0.30 if not bold else 0.33
    if ch in _WIDE:
        return 0.85 if not bold else 0.90
    if ch in _CAPS:
        return 0.68 if not bold else 0.72
    if ch.isdigit():
        return 0.556
    return 0.50 if not bold else 0.55


def _text_w(s, size, bold=False):
    return sum(_char_w(c, bold) for c in s) * size


def _wrap_paragraph(text, size, max_w, bold=False):
    """Word-wrap one paragraph to a list of lines fitting max_w points."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w) if cur else w
        if _text_w(cand, size, bold) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
        # A single word longer than the line: hard-split it.
        while _text_w(cur, size, bold) > max_w:
            cut = 1
            while cut < len(cur) and _text_w(cur[:cut + 1], size, bold) <= max_w:
                cut += 1
            lines.append(cur[:cut])
            cur = cur[cut:]
    if cur:
        lines.append(cur)
    return lines or [""]


def _pdf_esc(s):
    """Escape one text run for a PDF content stream.

    2026-12-04 (fix): text is encoded as Windows-1252 (WinAnsi),
    the encoding the Helvetica base-14 fonts are declared with
    below — WinAnsi HAS the em-dash (0x97), en-dash (0x96) and
    curly quotes (0x91-0x94), so "global warming—the ongoing
    increase" no longer becomes "warming?the". The old latin-1
    encode with "replace" turned every such character into "?".
    Characters with no WinAnsi byte (arrows, rupee sign, check
    marks, ...) are translated to plain ASCII first; anything left
    still falls back to "?" rather than breaking the stream."""
    return _pdf_latin(s).replace("\\", "\\\\") \
        .replace("(", "\\(").replace(")", "\\)")


# Characters outside WinAnsi, mapped to plain-ASCII equivalents
# before encoding (never silently dropped, never "?").
_PDF_TEXT_MAP = {
    "\u2014": "\u2014",  # em-dash: native in WinAnsi (0x97), keep
    "\u2013": "\u2013",  # en-dash: native in WinAnsi (0x96), keep
    "\u2212": "-",       # minus sign
    "\u2192": "->", "\u2190": "<-", "\u2194": "<->",
    "\u21d2": "=>", "\u20b9": "Rs. ", "\u2713": "v",
    "\u2714": "v", "\u2605": "*", "\u2022": "-",
    "\u2026": "...", "\u00a0": " ",
}


def _pdf_latin(s):
    out = []
    for ch in (s or ""):
        if ch in _PDF_TEXT_MAP:
            out.append(_PDF_TEXT_MAP[ch])
        else:
            out.append(ch)
    return "".join(out).encode("cp1252", "replace").decode("cp1252")


def pdf_bytes(doc):
    """Build a professional multi-page PDF (hand-built, stdlib only).

    ENGLISH ONLY — raises ValueError("bengali-print") for a Bengali
    document: the server cannot shape Bengali in a hand-built PDF.
    Title bold + centred + larger, headings bold, body justified
    (word-spacing), 1-inch margins, pagination, page numbers.
    """
    d = _norm_doc(doc)
    if d["lang"] == "bn":
        raise ValueError("bengali-print")

    # Page geometry (Letter, points).
    PAGE_W, PAGE_H = 612.0, 792.0
    MARGIN = 72.0
    TEXT_W = PAGE_W - 2 * MARGIN
    TOP_Y = PAGE_H - MARGIN
    BOTTOM_Y = MARGIN + 24.0  # room for the page number
    TITLE_SIZE, HEAD_SIZE, BODY_SIZE = 20.0, 14.0, 12.0
    TITLE_LEAD, HEAD_LEAD, BODY_LEAD = 30.0, 24.0, 19.0

    # Lay out into pages: each entry is (text, size, bold, kind, justify).
    pages = []
    cur_page, y = [], TOP_Y
    def _new_page():
        nonlocal cur_page, y
        pages.append(cur_page)
        cur_page, y = [], TOP_Y
    def _need(lead):
        nonlocal y
        if y - lead < BOTTOM_Y:
            _new_page()

    # 2026-12-04 (fix): a long title used to be drawn on ONE centred
    # line, so it was clipped at both edges. Wrap it like a paragraph
    # (each line centred) instead.
    title_lines = _wrap_paragraph(d["title"], TITLE_SIZE, TEXT_W, bold=True)
    for _ln in title_lines:
        _need(TITLE_LEAD)
        cur_page.append(("title", _ln, TITLE_SIZE, True, False))
        y -= TITLE_LEAD
    y -= 10.0
    for b in d["blocks"]:
        if b["kind"] == "h":
            _need(HEAD_LEAD + 6.0)
            y -= 6.0
            cur_page.append(("head", b["text"], HEAD_SIZE, True, False))
            y -= HEAD_LEAD
        else:
            lines = _wrap_paragraph(b["text"], BODY_SIZE, TEXT_W)
            for i, ln in enumerate(lines):
                last = (i == len(lines) - 1)
                _need(BODY_LEAD)
                cur_page.append(("body", ln, BODY_SIZE, False,
                                 not last and " " in ln))
                y -= BODY_LEAD
            y -= 6.0  # paragraph gap
    if cur_page:
        pages.append(cur_page)
    total = len(pages)

    # Build PDF objects. Fonts: 1=Catalog 2=Pages 3..=page objs, then
    # font objs, then content objs — collect in order, assign numbers.
    objects = []  # bytes, index+1 == object number

    def _page_ops(lines, page_no):
        ops = []
        yy = TOP_Y
        for _i, (kind, text, size, bold, justify) in enumerate(lines):
            font = "/F2" if bold else "/F1"
            tw = 0.0
            if justify:
                slack = TEXT_W - _text_w(text, size, bold)
                gaps = text.count(" ")
                if gaps > 0 and slack > 0:
                    tw = slack / gaps
            if kind == "title":
                x = MARGIN + (TEXT_W - _text_w(text, size, bold)) / 2.0
            else:
                x = MARGIN
            if tw:
                ops.append("BT %s %s Tf %.2f Tw %.2f %.2f Td (%s) Tj 0 Tw ET"
                           % (font, _fmt_num(size), tw, x, yy, _pdf_esc(text)))
            else:
                ops.append("BT %s %s Tf %.2f %.2f Td (%s) Tj ET"
                           % (font, _fmt_num(size), x, yy, _pdf_esc(text)))
            yy -= TITLE_LEAD if kind == "title" else (
                HEAD_LEAD if kind == "head" else BODY_LEAD)
            if kind == "title" and (_i == len(lines) - 1
                                    or lines[_i + 1][0] != "title"):
                yy -= 10.0  # gap after the LAST title line only
        # Page number, centred at the foot.
        label = "Page %d of %d" % (page_no, total)
        x = MARGIN + (TEXT_W - _text_w(label, 10.0)) / 2.0
        ops.append("BT /F1 10 Tf %.2f 36 Td (%s) Tj ET"
                   % (x, _pdf_esc(label)))
        return "\n".join(ops).encode("cp1252", "replace")

    # Object numbering: 1 Catalog, 2 Pages, then per page: page obj +
    # content obj, then F1 (Helvetica) and F2 (Helvetica-Bold).
    n_pages = len(pages)
    page_obj_no = [3 + 2 * i for i in range(n_pages)]
    content_obj_no = [4 + 2 * i for i in range(n_pages)]
    font1_no = 3 + 2 * n_pages
    font2_no = 4 + 2 * n_pages
    total_objs = font2_no

    kids = " ".join("%d 0 R" % n for n in page_obj_no)
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")                    # 1
    objects.append(b"<< /Type /Pages /Kids [%s] /Count %d >>"
                   % (kids.encode(), n_pages))                              # 2
    for i in range(n_pages):
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> "
            b"/Contents %d 0 R >>" % (font1_no, font2_no, content_obj_no[i]))
        content = _page_ops(pages[i], i + 1)
        objects.append(b"<< /Length %d >>\nstream\n" % len(content)
                       + content + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref_pos = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (total_objs + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += (b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
            % (total_objs + 1, xref_pos))
    return bytes(out)


def _fmt_num(v):
    if v == int(v):
        return str(int(v))
    return "%.2f" % v
