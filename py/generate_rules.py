"""Render the two Chinese tabletop references from the root Markdown rulebooks with ReportLab."""
from pathlib import Path
import re

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "text" / "rules"
W, H = A4
INK, ACCENT = "#172e40", "#8b3427"


def layout(lines, size):
    y = H - 75
    rows = []
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith(("<font", "<div", "</font", "---")):
            continue
        indent = len(raw) - len(raw.lstrip())
        x = 36 + indent * 5
        if s.startswith("### "):
            y -= 11
            rows.append((35, y, "bold", size + 2, ACCENT, s[4:]))
            y -= size + 9
            continue
        note = s.startswith("> ")
        item = s.startswith("- ")
        if item or note:
            s = s[2:]
        numbered = bool(re.match(r"^\d+\. ", s))
        face = "bold" if numbered else "regular"
        color = "#3b6369" if note else INK
        if item:
            rows.append((x, y, "bold", size, ACCENT, "·"))
            x += 11
        while s:
            n = min(65, len(s))
            while pdfmetrics.stringWidth(s[:n], face, size) > W - x - 34:
                n -= 1
            if n < len(s):
                n = min(n, len(s) - 5)
                while s[n] in "，。、：；）>】" or s[n-1] in "（<【":
                    n -= 1
            rows.append((x, y, face, size, color, s[:n]))
            s = s[n:]
            y -= size * 1.37
        y -= 2
    return rows, y


def render(name, document):
    source = (ROOT / document).read_text(encoding="utf8")
    content, divider, _ = source.partition("\n## 参考资料")
    if not divider:
        raise ValueError("Missing reference section in " + document)
    pages = [part.split("\n", 1) for part in content.split("\n## ")[1:]]
    if not pages:
        raise ValueError("Missing pages in " + document)
    canvas = Canvas(str(RULES / (name + ".pdf")), pagesize=A4, invariant=True)
    canvas.setTitle("军务长第二版 · " + document[:-3])
    for num, (title, page) in enumerate(pages, 1):
        for step in range(56, 35, -1):
            rows, bottom = layout(page.splitlines(), step / 4)
            if bottom > 29:
                break
        else:
            raise ValueError("Reference too long: " + title)
        canvas.setFillColor(INK)
        canvas.rect(0, H - 58, W, 58, fill=1, stroke=0)
        canvas.setFillColor("#ffffff")
        canvas.setFont("bold", 20)
        canvas.drawString(34, H - 38, title)
        canvas.setFont("regular", 12)
        canvas.drawRightString(W - 34, H - 36, "军务长  /  第二版")
        for x, y, face, size, color, line in rows:
            canvas.setFillColor(color)
            canvas.setFont(face, size)
            canvas.drawString(x, y, line)
        canvas.setStrokeColor("#b8c4ca")
        canvas.line(35, 32, W - 35, 32)
        canvas.setFont("regular", 9)
        canvas.setFillColor(INK)
        canvas.drawString(35, 17, "QUARTERMASTER GENERAL     /     历史变体")
        canvas.drawRightString(W - 35, 17, f"{num}   /   {len(pages)}")
        canvas.showPage()
    canvas.save()
    # Keep the previous Markdown entry points in sync for readers of older links.
    (RULES / (name + ".md")).write_text(content.splitlines()[0] + "\n\n" + "\n\n".join(
        f"## {title}\n{page.rstrip()}" for title, page in pages
    ) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    for style, filename in [("regular", "msyh.ttc"), ("bold", "msyhbd.ttc")]:
        pdfmetrics.registerFont(TTFont(style, str(ROOT / "resources" / filename)))
    render("QMG_rule", "《军务长第二版》规则速览.md")
    render("QMG_rule_hv", "“历史变体”规则.md")
