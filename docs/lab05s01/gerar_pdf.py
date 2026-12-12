"""Gera o PDF da Lab05S01 a partir do README.md e dos PNGs. Dependências: reportlab e Pillow."""
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, A3, landscape, portrait
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

pdfmetrics.registerFont(TTFont("Arial", r"C:\Windows\Fonts\arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", r"C:\Windows\Fonts\arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Consolas", r"C:\Windows\Fonts\consola.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold")

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "images"
OUT = ROOT / "Lab05S01_Moeda_Estudantil.pdf"
SKIP_SECTIONS = {"PDF de entrega", "Artefatos"}

BODY = ParagraphStyle("body", fontName="Arial", fontSize=10, leading=13.5, spaceAfter=5)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.5, leading=11, spaceAfter=0)
H1 = ParagraphStyle("h1", fontName="Arial-Bold", fontSize=17, leading=21, spaceAfter=8)
H2 = ParagraphStyle("h2", fontName="Arial-Bold", fontSize=13.5, leading=17, spaceBefore=8, spaceAfter=6,
                    textColor=colors.HexColor("#1A5276"))
H3 = ParagraphStyle("h3", fontName="Arial-Bold", fontSize=11, leading=14, spaceBefore=6, spaceAfter=4)
BULLET = ParagraphStyle("bullet", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=2)

DIAGRAMS = [
    ("2.3 — Diagrama de estados: TransacaoResgate", "estados-resgate.png", A4),
    ("2.3 — Diagrama de visão geral: ciclo de vida do resgate", "visao-geral-resgate.png", A3),
    ("2.3 — Estrutura do padrão State", "classes-state-resgate.png", A4),
    ("2.6 — Diagrama de estados: RegistroOperacao", "estados-operacao.png", A4),
    ("2.6 — Diagrama de visão geral: histórico e estorno", "visao-geral-operacoes.png", A3),
    ("2.6 — Estrutura do padrão Command", "classes-command-operacoes.png", A4),
]


def inline(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r'<font name="Consolas">\1</font>', text)
    return text


def table(rows: list[str], width: float) -> Table:
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(set(c) <= set("-: ") for c in r)]
    data = [[Paragraph(("<b>%s</b>" if i == 0 else "%s") % inline(c), CELL) for c in r]
            for i, r in enumerate(cells)]
    ncols = len(cells[0])
    weights = {3: [1.7, 1.0, 2.8], 4: [0.4, 1.8, 0.8, 2.4]}.get(ncols, [1.0] * ncols)
    total = sum(weights)
    t = Table(data, colWidths=[width * w / total for w in weights], repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#AAB7B8")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF2F8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def markdown_story(width: float) -> list:
    lines = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    story, skipping, in_code, i = [], False, False, 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            in_code = not in_code
            i += 1
            continue
        if in_code:
            i += 1
            continue
        if line.startswith("## "):
            title = line[3:].strip()
            skipping = title in SKIP_SECTIONS
            if not skipping:
                if title.startswith("Funcionalidade"):
                    story.append(PageBreak())
                story.append(Paragraph(inline(title), H2))
        elif skipping or not line.strip() or line.strip() == "---":
            pass
        elif line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), H1))
        elif line.startswith("### "):
            story.append(Paragraph(inline(line[4:]), H3))
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            story += [table(rows, width), Spacer(1, 6)]
            continue
        elif line.startswith("- "):
            story.append(Paragraph(inline(line[2:]), BULLET, bulletText="•"))
        else:
            story.append(Paragraph(inline(line), BODY))
        i += 1
    return story


def page_size(filename: str, size) -> tuple:
    image_w, image_h = ImageReader(str(IMAGES / filename)).getSize()
    return portrait(size) if image_h > image_w else landscape(size)


def build() -> Path:
    margin = 15 * mm
    text_w, text_h = portrait(A4)
    doc = BaseDocTemplate(str(OUT), pagesize=A4, title="Lab05S01 — Moeda Estudantil",
                          leftMargin=margin, rightMargin=margin, topMargin=margin, bottomMargin=margin)
    templates = [PageTemplate(id="texto", pagesize=A4,
                              frames=[Frame(margin, margin, text_w - 2 * margin, text_h - 2 * margin)])]
    for _, filename, size in DIAGRAMS:
        w, h = page_size(filename, size)
        pid = "diag-%dx%d" % (w, h)
        if all(t.id != pid for t in templates):
            templates.append(PageTemplate(id=pid, pagesize=(w, h),
                                          frames=[Frame(margin, margin, w - 2 * margin, h - 2 * margin)]))
    doc.addPageTemplates(templates)

    story = markdown_story(text_w - 2 * margin)
    for title, filename, size in DIAGRAMS:
        w, h = page_size(filename, size)
        story += [NextPageTemplate("diag-%dx%d" % (w, h)), PageBreak(), Paragraph(title, H2)]
        image_w, image_h = ImageReader(str(IMAGES / filename)).getSize()
        avail_w, avail_h = w - 2 * margin - 12, h - 2 * margin - 40
        ratio = min(avail_w / image_w, avail_h / image_h)
        story.append(Image(str(IMAGES / filename), width=image_w * ratio, height=image_h * ratio))
    doc.build(story)
    return OUT


if __name__ == "__main__":
    print(f"PDF gerado: {build()}")
