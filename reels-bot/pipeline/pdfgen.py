import os
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

_REG = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"]
_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"]


def _fonts():
    r = next((p for p in _REG if os.path.exists(p)), None)
    b = next((p for p in _BOLD if os.path.exists(p)), None)
    if r and b:
        pdfmetrics.registerFont(TTFont("DV", r))
        pdfmetrics.registerFont(TTFont("DV-B", b))
        return "DV", "DV-B"
    return "Helvetica", "Helvetica-Bold"


def make_pdf(path, resource, series, part, channel, link=None, credits=None):
    f, fb = _fonts()
    h1 = ParagraphStyle("h1", fontName=fb, fontSize=21, leading=26, textColor=colors.HexColor("#111827"), spaceAfter=4)
    sub = ParagraphStyle("sub", fontName=f, fontSize=10, leading=14, textColor=colors.HexColor("#6b7280"))
    h2 = ParagraphStyle("h2", fontName=fb, fontSize=14, leading=18, textColor=colors.HexColor("#1d4ed8"), spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("b", fontName=f, fontSize=10.5, leading=15.5, leftIndent=12, bulletIndent=0, spaceAfter=3)
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title=resource["title"], author=channel)
    st = [Paragraph(escape(resource["title"]), h1),
          Paragraph(escape(f"{series} • Part {part} • {channel}"), sub)]
    if link:
        st.append(Paragraph(f'Source / Link: <font color="#1d4ed8">{escape(link)}</font>', sub))
    st += [Spacer(1, 4), HRFlowable(width="100%", color=colors.HexColor("#d1d5db"))]
    for s in resource["sections"]:
        st.append(Paragraph(escape(s["heading"]), h2))
        for p in s["points"]:
            st.append(Paragraph(escape(p), body, bulletText="•"))
    if credits:
        st.append(Paragraph("Image credits", h2))
        for c in credits:
            line = f"{c.get('title','')} — {c.get('artist','')} ({c.get('license','')}) via {c.get('source','')} {c.get('url','')}"
            st.append(Paragraph(escape(line), sub))
    st += [Spacer(1, 14), HRFlowable(width="100%", color=colors.HexColor("#d1d5db")),
           Paragraph(escape(f"Aur aisi series ke liye follow karo {channel}"), sub)]
    doc.build(st)
