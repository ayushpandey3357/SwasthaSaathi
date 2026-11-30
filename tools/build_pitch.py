"""Build the text-readable 16:9 pitch deck. Run: python tools/build_pitch.py"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/pitch-deck.pdf"
W, H = 960, 540
GREEN = colors.HexColor("#07574f")
INK = colors.HexColor("#142d2b")
MUTED = colors.HexColor("#3c5753")
STYLES = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=31, leading=36, textColor=INK),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=16, leading=22, textColor=MUTED),
    "head": ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=GREEN),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=16, leading=23, textColor=INK),
}


def paragraph(c, text, x, top, width, style):
    p = Paragraph(escape(text), STYLES[style])
    _, height = p.wrap(width, H)
    p.drawOn(c, x, top - height)
    return height


def main():
    slides = json.loads((ROOT / "docs/pitch-content.json").read_text())
    c = canvas.Canvas(str(OUT), pagesize=(W, H))
    c.setTitle("Swastha Saathi — Build for Bharat Round 2")
    c.setAuthor("Ayush Kumar Pandey")
    for number, slide in enumerate(slides, 1):
        c.setFillColor(colors.HexColor("#f5f9f8")); c.rect(0, 0, W, H, fill=1, stroke=0)
        c.setFillColor(GREEN); c.rect(0, H-10, W, 10, fill=1, stroke=0)
        c.setFont("Helvetica-Bold", 11); c.drawString(44, H-43, slide["kicker"])
        title_height = paragraph(c, slide["title"], 44, H-65, W-88, "title")
        subtitle_top = H-65-title_height-12
        subtitle_height = paragraph(c, slide["subtitle"], 44, subtitle_top, W-88, "subtitle")
        top = min(332, subtitle_top-subtitle_height-24)
        gap = 18; width = (W-88-2*gap)/3
        for index, (head, body) in enumerate(slide["blocks"]):
            x = 44+index*(width+gap)
            c.setFillColor(colors.white)
            c.roundRect(x, 68, width, top-68, 10, fill=1, stroke=0)
            head_height = paragraph(c, head, x+16, top-18, width-32, "head")
            body_top = top-18-head_height-13
            body_height = paragraph(c, body, x+16, body_top, width-32, "body")
            assert body_top-body_height >= 82, f"Slide {number} overflows: {head}"
        c.setFillColor(MUTED); c.setFont("Helvetica", 9)
        c.drawString(44, 36, slide.get("footer", "SWASTHA SAATHI · Working prototype · November 2026"))
        c.drawRightString(W-44, 36, f"{number:02d} / {len(slides):02d}")
        c.showPage()
    c.save()
    print(f"Created {OUT.relative_to(ROOT)} ({len(slides)} slides)")


if __name__ == "__main__":
    main()
