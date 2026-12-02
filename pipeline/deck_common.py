"""Shared slide primitives (Deck class) and data loaders for 04_build_decks.py."""
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "data" / "clean" / "eda_stats.json").read_text(encoding="utf-8"))
X = json.loads((ROOT / "data" / "clean" / "insight_stats.json").read_text(encoding="utf-8"))
L = json.loads((ROOT / "data" / "clean" / "cleaning_log.json").read_text(encoding="utf-8"))
EDA = ROOT / "figures" / "eda"
DSH = ROOT / "figures" / "dashboards"
OUT = ROOT / "deliverables"
TEAM = json.loads((ROOT / "team.json").read_text()) if (ROOT / "team.json").exists() else {
    "group": "[Group name]",
    "members": ["Ahmed Ashraf (532687)", "[Member 2 name]", "[Member 3 name]", "[Member 4 name]"]}
M = TEAM["members"]
OWN = TEAM.get("owners", {str(i + 1): m for i, m in enumerate(M)})

INK = RGBColor(0x1F, 0x2A, 0x37)
MUTED = RGBColor(0x5F, 0x6B, 0x7A)
ACCENT = RGBColor(0xB3, 0x26, 0x2D)
RULE = RGBColor(0xE3, 0xE6, 0xEA)
PANEL = RGBColor(0xF4, 0xF5, 0xF7)
FONT = "Segoe UI"
W, H = Inches(13.333), Inches(7.5)


def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def n(x):
    return f"{x:,}"


class Deck:
    def __init__(self, footer):
        self.p = Presentation()
        self.p.slide_width, self.p.slide_height = W, H
        self.footer = footer
        self.count = 0

    # ---------------------------------------------------------------- primitives
    def _text(self, slide, x, y, w, h, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
              spacing=1.1):
        tb = slide.shapes.add_textbox(x, y, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = Inches(0.05)
        tf.margin_top = tf.margin_bottom = Inches(0.02)
        if isinstance(paras, str):
            paras = [paras]
        for i, para in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = spacing
            runs = para if isinstance(para, list) else [(para, {})]
            for txt, st in runs:
                r = p.add_run()
                r.text = txt
                f = r.font
                f.name = FONT
                f.size = Pt(st.get("size", size))
                f.bold = st.get("bold", bold)
                f.color.rgb = st.get("color", color)
            if isinstance(para, list) and para and para[0][1].get("space_after") is not None:
                p.space_after = Pt(para[0][1]["space_after"])
            else:
                p.space_after = Pt(6)
        return tb

    def _rect(self, slide, x, y, w, h, fill, line=None):
        s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
        s.fill.solid()
        s.fill.fore_color.rgb = fill
        if line is None:
            s.line.fill.background()
        else:
            s.line.color.rgb = line
            s.line.width = Pt(0.75)
        s.shadow.inherit = False
        return s

    def new(self, title, kicker=None):
        self.count += 1
        s = self.p.slides.add_slide(self.p.slide_layouts[6])
        if kicker:
            self._text(s, Inches(0.6), Inches(0.35), Inches(12), Inches(0.35), kicker.upper(), size=11, color=ACCENT, bold=True)
        self._text(s, Inches(0.6), Inches(0.62), Inches(12.1), Inches(0.8), title, size=26, bold=True)
        self._rect(s, Inches(0.6), Inches(1.38), Inches(12.13), Emu(9144), RULE)
        self._text(s, Inches(0.6), Inches(7.05), Inches(10), Inches(0.3), self.footer, size=9, color=MUTED)
        self._text(s, Inches(11.9), Inches(7.05), Inches(0.83), Inches(0.3), str(self.count), size=9, color=MUTED,
                   align=PP_ALIGN.RIGHT)
        return s

    def bullets(self, s, items, x=Inches(0.6), y=Inches(1.6), w=Inches(12.1), h=Inches(5.3), size=16):
        paras = []
        for it in items:
            if isinstance(it, tuple):
                head, body = it
                paras.append([(head + "  ", {"bold": True, "size": size}), (body, {"size": size, "color": INK})])
            else:
                paras.append([("–  " + it, {"size": size})])
        return self._text(s, x, y, w, h, paras, size=size)

    def image(self, s, path, x, y, w=None, h=None, caption=None):
        im = Image.open(path)
        ar = im.width / im.height
        if w is not None and h is not None:
            if w / h > ar:
                w = int(h * ar)
            else:
                h = int(w / ar)
        elif w is not None:
            h = int(w / ar)
        else:
            w = int(h * ar)
        s.shapes.add_picture(str(path), x, y, w, h)
        if caption:
            self._text(s, x, y + h + Inches(0.05), w, Inches(0.4), caption, size=10, color=MUTED)
        return w, h

    def table(self, s, rows, x, y, w, col_w, size=11, header_fill=INK, row_h=Inches(0.3)):
        t = s.shapes.add_table(len(rows), len(rows[0]), x, y, w, row_h * len(rows)).table
        for j, cw in enumerate(col_w):
            t.columns[j].width = cw
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                c = t.cell(i, j)
                c.text = str(val)
                c.margin_left = c.margin_right = Inches(0.06)
                c.margin_top = c.margin_bottom = Inches(0.03)
                p = c.text_frame.paragraphs[0]
                for r in p.runs:
                    r.font.name = FONT
                    r.font.size = Pt(size)
                    r.font.bold = i == 0
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else INK
                c.fill.solid()
                c.fill.fore_color.rgb = header_fill if i == 0 else (PANEL if i % 2 == 0 else RGBColor(0xFF, 0xFF, 0xFF))
        return t

    def stat(self, s, x, y, w, big, label, color=INK):
        self._rect(s, x, y, w, Inches(1.25), PANEL)
        self._text(s, x + Inches(0.15), y + Inches(0.08), w - Inches(0.3), Inches(0.65), big, size=30, bold=True, color=color)
        self._text(s, x + Inches(0.15), y + Inches(0.75), w - Inches(0.3), Inches(0.5), label, size=13, color=MUTED)

    def note(self, s, text):
        s.notes_slide.notes_text_frame.text = text

    def title_slide(self, title, subtitle, lines):
        self.count += 1
        s = self.p.slides.add_slide(self.p.slide_layouts[6])
        self._rect(s, 0, 0, W, H, INK)
        self._rect(s, Inches(0.8), Inches(1.45), Inches(1.2), Emu(38100), ACCENT)
        self._text(s, Inches(0.8), Inches(1.7), Inches(11.5), Inches(2.3), title, size=38, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF),
                   anchor=MSO_ANCHOR.BOTTOM, spacing=1.0)
        self._text(s, Inches(0.8), Inches(4.15), Inches(11.5), Inches(0.9), subtitle, size=18, color=RGBColor(0xD7, 0xDD, 0xE5))
        self._text(s, Inches(0.8), Inches(5.25), Inches(11.5), Inches(1.6), lines, size=13, color=RGBColor(0xD7, 0xDD, 0xE5))
        return s

    def save(self, path):
        self.p.save(path)
        print("saved", path, self.count, "slides")

