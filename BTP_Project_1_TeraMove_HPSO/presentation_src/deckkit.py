"""Black, white and grey 'book' slide kit built on python-pptx.

Every slide has: a small running head (section, small caps), a serif title with a thin rule,
a content area, and a footer with an optional starred source line and the slide number.

    from deckkit import Deck, IN
    d = Deck("TeraMove")
    d.title_slide("TeraMove", "Context-aware ...", ["Name (ID)", ...], "Dr. ...", "December 2026")
    d.section("I", "Problem")
    s = d.slide("Why THz links break", "I · Problem")
    d.bullets(s, ["...", "..."], 0.7, 1.9, 6.0, 4.0)
    d.image(s, "fig.png", 7.0, 1.8, 5.6, 4.6, caption="...")
    d.credit(s, "Bilgin et al., ICC Workshops 2019")
    d.notes(s, "What to say ...")
    d.save("Presentation.pptx")
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

IN = Inches
SERIF = "EB Garamond"
INK = RGBColor(0x14, 0x14, 0x14)
DGREY = RGBColor(0x4D, 0x4D, 0x4D)
MGREY = RGBColor(0x8C, 0x8C, 0x8C)
LGREY = RGBColor(0xD1, 0xD1, 0xD1)
PGREY = RGBColor(0xF1, 0xF1, 0xF1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
W, H = 13.333, 7.5


def _noshadow(shape):
    spPr = shape._element.spPr
    if spPr.find(qn("a:effectLst")) is None:
        spPr.append(spPr.makeelement(qn("a:effectLst"), {}))
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)


def _font(run, size, color=INK, bold=False, italic=False, name=SERIF, spacing=None):
    f = run.font
    f.name = name
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = rpr.makeelement(qn(tag), {})
            rpr.append(el)
        el.set("typeface", name)
    if spacing is not None:
        rpr.set("spc", str(int(spacing * 100)))


class Deck:
    def __init__(self, short_title):
        self.prs = Presentation()
        self.prs.slide_width = IN(W)
        self.prs.slide_height = IN(H)
        self.blank = self.prs.slide_layouts[6]
        self.short = short_title
        self.numbered = []  # slides that get "n / N"

    # ---------- primitives ----------
    def text(self, slide, x, y, w, h, text, size=18, color=INK, bold=False, italic=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=None, line=1.0, caps=False):
        tb = slide.shapes.add_textbox(IN(x), IN(y), IN(w), IN(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = IN(0.02)
        tf.margin_top = tf.margin_bottom = IN(0.02)
        tf.vertical_anchor = anchor
        lines = text if isinstance(text, list) else [text]
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line
            r = p.add_run()
            r.text = ln.upper() if caps else ln
            _font(r, size, color, bold, italic, spacing=spacing)
        return tb

    def rule(self, slide, x1, y1, x2, y2, color=LGREY, width=0.75):
        c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, IN(x1), IN(y1), IN(x2), IN(y2))
        _noshadow(c)
        c.line.color.rgb = color
        c.line.width = Pt(width)
        return c

    def box(self, slide, x, y, w, h, fill=WHITE, line=INK, width=0.75, shape=MSO_SHAPE.RECTANGLE):
        s = slide.shapes.add_shape(shape, IN(x), IN(y), IN(w), IN(h))
        _noshadow(s)
        if fill is None:
            s.fill.background()
        else:
            s.fill.solid()
            s.fill.fore_color.rgb = fill
        if line is None:
            s.line.fill.background()
        else:
            s.line.color.rgb = line
            s.line.width = Pt(width)
        return s

    # ---------- slide types ----------
    def title_slide(self, title, subtitle, team, supervisor, date, kicker="B.Tech Project · Final Presentation"):
        s = self.prs.slides.add_slide(self.blank)
        self.rule(s, 0.9, 0.62, W - 0.9, 0.62, DGREY, 1.6)
        self.rule(s, 0.9, 0.70, W - 0.9, 0.70, DGREY, 0.5)
        self.text(s, 0.9, 0.95, W - 1.8, 0.4, "Indian Institute of Technology Bhilai", 15, DGREY,
                  align=PP_ALIGN.CENTER, spacing=2.5, caps=True)
        self.text(s, 0.9, 1.32, W - 1.8, 0.35, "Department of Computer Science and Engineering", 13, MGREY,
                  align=PP_ALIGN.CENTER, italic=True)
        self.text(s, 0.9, 2.05, W - 1.8, 0.35, kicker, 13, MGREY, align=PP_ALIGN.CENTER, spacing=3, caps=True)
        self.text(s, 0.9, 2.45, W - 1.8, 1.0, title, 50, INK, align=PP_ALIGN.CENTER)
        self.text(s, 1.4, 3.45, W - 2.8, 0.9, subtitle, 22, DGREY, italic=True, align=PP_ALIGN.CENTER)
        # ornament
        cx = W / 2
        self.rule(s, cx - 1.6, 4.55, cx - 0.16, 4.55, MGREY, 0.75)
        self.rule(s, cx + 0.16, 4.55, cx + 1.6, 4.55, MGREY, 0.75)
        d = self.box(s, cx - 0.08, 4.47, 0.16, 0.16, fill=WHITE, line=MGREY, shape=MSO_SHAPE.DIAMOND)
        d.rotation = 0
        self.text(s, 0.9, 4.85, W - 1.8, 0.3, "Presented by", 12, MGREY, align=PP_ALIGN.CENTER, spacing=2, caps=True)
        self.text(s, 0.9, 5.15, W - 1.8, 0.8, team, 18, INK, align=PP_ALIGN.CENTER)
        self.text(s, 0.9, 5.95, W - 1.8, 0.3, "Supervisor", 12, MGREY, align=PP_ALIGN.CENTER, spacing=2, caps=True)
        self.text(s, 0.9, 6.22, W - 1.8, 0.4, f"{supervisor}   ·   {date}", 16, INK, align=PP_ALIGN.CENTER)
        self.rule(s, 0.9, 6.85, W - 0.9, 6.85, DGREY, 0.5)
        self.rule(s, 0.9, 6.93, W - 0.9, 6.93, DGREY, 1.6)
        return s

    def section(self, numeral, title, subtitle=None):
        s = self.prs.slides.add_slide(self.blank)
        self.text(s, 0.9, 1.7, W - 1.8, 1.6, numeral, 96, LGREY, align=PP_ALIGN.CENTER)
        self.text(s, 0.9, 3.45, W - 1.8, 0.9, title, 40, INK, align=PP_ALIGN.CENTER)
        cx = W / 2
        self.rule(s, cx - 1.2, 4.45, cx + 1.2, 4.45, MGREY, 0.75)
        if subtitle:
            self.text(s, 1.5, 4.65, W - 3.0, 0.9, subtitle, 18, DGREY, italic=True, align=PP_ALIGN.CENTER)
        self.numbered.append(s)
        return s

    def slide(self, title, running_head):
        s = self.prs.slides.add_slide(self.blank)
        self.text(s, 0.7, 0.28, 8.0, 0.3, running_head, 11, MGREY, spacing=2, caps=True)
        self.text(s, W - 5.7, 0.28, 5.0, 0.3, self.short, 11, MGREY, italic=True, align=PP_ALIGN.RIGHT)
        self.text(s, 0.7, 0.62, W - 1.4, 0.8, title, 32, INK, anchor=MSO_ANCHOR.BOTTOM)
        self.rule(s, 0.7, 1.5, W - 0.7, 1.5, DGREY, 0.75)
        self.rule(s, 0.7, 6.92, W - 0.7, 6.92, LGREY, 0.5)
        self.numbered.append(s)
        return s

    # ---------- content helpers ----------
    def bullets(self, slide, items, x, y, w, h, size=20, gap=10, sub_size=None):
        """items: list of str or (str, [sub-items])."""
        tb = slide.shapes.add_textbox(IN(x), IN(y), IN(w), IN(h))
        tf = tb.text_frame
        tf.word_wrap = True
        first = True
        sub_size = sub_size or size - 3
        for it in items:
            main, subs = (it, []) if isinstance(it, str) else it
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_before = Pt(gap)
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(IN(0.3))))
            pPr.set("indent", str(-int(IN(0.3))))
            r = p.add_run()
            r.text = "•\t"
            _font(r, size - 2, MGREY)
            r2 = p.add_run()
            r2.text = main
            _font(r2, size, INK)
            for sub in subs:
                q = tf.add_paragraph()
                q.space_before = Pt(3)
                q.level = 1
                r = q.add_run()
                r.text = "      –  " + sub
                _font(r, sub_size, DGREY)
        return tb

    def image(self, slide, path, x, y, w, h, caption=None, align="center", border=False):
        """Fit image inside box (x, y, w, h) keeping aspect ratio."""
        iw, ih = Image.open(path).size
        scale = min(w / iw, h / ih)
        pw, ph = iw * scale, ih * scale
        px = x + (w - pw) / 2 if align == "center" else x
        py = y + (h - ph) / 2 if caption is None else y
        pic = slide.shapes.add_picture(str(path), IN(px), IN(py), IN(pw), IN(ph))
        if border:
            pic.line.color.rgb = LGREY
            pic.line.width = Pt(0.75)
        if caption:
            self.text(slide, x, py + ph + 0.06, w, 0.4, caption, 12, DGREY, italic=True, align=PP_ALIGN.CENTER)
        return pic

    def stat(self, slide, x, y, w, h, number, label, dark=False):
        self.box(slide, x, y, w, h, fill=DGREY if dark else PGREY, line=None)
        self.text(slide, x, y + 0.12, w, h * 0.55, number, 40, WHITE if dark else INK,
                  align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        self.text(slide, x + 0.15, y + h * 0.58, w - 0.3, h * 0.4, label, 14, WHITE if dark else DGREY,
                  italic=True, align=PP_ALIGN.CENTER)

    def note_box(self, slide, text, x, y, w, h, size=17, title=None):
        self.box(slide, x, y, w, h, fill=PGREY, line=None)
        self.box(slide, x, y, 0.06, h, fill=DGREY, line=None)
        if title:
            self.text(slide, x + 0.25, y + 0.12, w - 0.4, 0.35, title, 12, DGREY, spacing=2, caps=True)
            self.text(slide, x + 0.25, y + 0.45, w - 0.4, h - 0.5, text, size, INK)
        else:
            self.text(slide, x + 0.25, y + 0.1, w - 0.4, h - 0.2, text, size, INK, anchor=MSO_ANCHOR.MIDDLE)

    def table(self, slide, rows, x, y, w, h, col_w=None, size=14, header=True, bold_rows=(), align_cols=None):
        nr, nc = len(rows), len(rows[0])
        gt = slide.shapes.add_table(nr, nc, IN(x), IN(y), IN(w), IN(h))
        tbl = gt.table
        tblPr = tbl._tbl.tblPr
        style = tblPr.find(qn("a:tableStyleId"))
        if style is None:
            style = tblPr.makeelement(qn("a:tableStyleId"), {})
            tblPr.append(style)
        style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # 'No Style, Table Grid'
        tblPr.set("firstRow", "0")
        tblPr.set("bandRow", "0")
        if col_w:
            for i, cw in enumerate(col_w):
                tbl.columns[i].width = IN(cw)
        for r in range(nr):
            for c in range(nc):
                cell = tbl.cell(r, c)
                cell.margin_left = cell.margin_right = IN(0.08)
                cell.margin_top = cell.margin_bottom = IN(0.04)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                is_h = header and r == 0
                cell.fill.solid()
                cell.fill.fore_color.rgb = PGREY if is_h else WHITE
                tf = cell.text_frame
                tf.paragraphs[0].text = ""
                run = tf.paragraphs[0].add_run()
                run.text = str(rows[r][c])
                al = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
                if align_cols and c in align_cols:
                    al = align_cols[c]
                tf.paragraphs[0].alignment = al
                _font(run, size, INK, bold=(r in bold_rows), italic=is_h)
                self._cell_borders(cell, r, nr, header)
        return gt

    @staticmethod
    def _cell_borders(cell, r, nr, header):
        tcPr = cell._tc.get_or_add_tcPr()
        for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
            ln = tcPr.find(qn(tag))
            if ln is not None:
                tcPr.remove(ln)

        def add(tag, w_pt, rgb):
            ln = tcPr.makeelement(qn(tag), {"w": str(int(w_pt * 12700)), "cmpd": "sng"})
            if rgb is None:
                ln.append(ln.makeelement(qn("a:noFill"), {}))
            else:
                sf = ln.makeelement(qn("a:solidFill"), {})
                sf.append(sf.makeelement(qn("a:srgbClr"), {"val": rgb}))
                ln.append(sf)
            tcPr.append(ln)

        add("a:lnL", 0, None)
        add("a:lnR", 0, None)
        top = 1.2 if r == 0 else (0.8 if header and r == 1 else 0.4)
        add("a:lnT", top, "141414" if (r == 0 or (header and r == 1)) else "D1D1D1")
        add("a:lnB", 1.2 if r == nr - 1 else 0.4, "141414" if r == nr - 1 else "D1D1D1")

    def credit(self, slide, text):
        self.text(slide, 0.7, 6.98, W - 2.6, 0.35, "* " + text, 10, MGREY, italic=True)

    def notes(self, slide, text):
        slide.notes_slide.notes_text_frame.text = text

    def closing(self, title="Thank you", subtitle="Questions and discussion", lines=None):
        s = self.prs.slides.add_slide(self.blank)
        self.rule(s, 0.9, 0.62, W - 0.9, 0.62, DGREY, 1.6)
        self.rule(s, 0.9, 0.70, W - 0.9, 0.70, DGREY, 0.5)
        self.text(s, 0.9, 2.3, W - 1.8, 1.2, title, 60, INK, align=PP_ALIGN.CENTER)
        self.text(s, 0.9, 3.55, W - 1.8, 0.6, subtitle, 22, DGREY, italic=True, align=PP_ALIGN.CENTER)
        cx = W / 2
        self.rule(s, cx - 1.2, 4.35, cx + 1.2, 4.35, MGREY, 0.75)
        if lines:
            self.text(s, 1.5, 4.6, W - 3.0, 1.8, lines, 15, DGREY, align=PP_ALIGN.CENTER)
        self.rule(s, 0.9, 6.85, W - 0.9, 6.85, DGREY, 0.5)
        self.rule(s, 0.9, 6.93, W - 0.9, 6.93, DGREY, 1.6)
        return s

    def save(self, path, title="", author="", subject="B.Tech Project, IIT Bhilai"):
        import datetime
        cp = self.prs.core_properties
        now = datetime.datetime.now()
        cp.title, cp.author, cp.last_modified_by = title or self.short, author, author
        cp.subject, cp.comments, cp.keywords, cp.category = subject, subject, "THz", "Presentation"
        cp.created = cp.modified = now
        cp.revision = 1
        slides = list(self.prs.slides)
        n = len(slides)
        for s in self.numbered:
            i = slides.index(s) + 1
            self.text(s, W - 1.9, 6.98, 1.2, 0.35, f"{i} / {n}", 11, MGREY, align=PP_ALIGN.RIGHT)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(path))
