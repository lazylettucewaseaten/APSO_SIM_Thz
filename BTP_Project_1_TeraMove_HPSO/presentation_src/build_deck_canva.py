"""Builds Presentation.pptx in the Canva "Blue and Beige Simple Project Proposal" style.

Content = the latest deck edited in Canva (canva_source/Presentation_canva_latest.pptx, 41 slides).
Design  = the Canva template (canva_source/template_blue_beige.pptx): beige #F4EDE2 background,
navy #303870 bar on the right, Agrandir Wide Bold titles, Nunito body (both embedded in the file).
Figures = colour originals: paper/figures (rasterised to assets/paper_*.png), results/figures,
navy-recoloured TikZ diagrams (diagrams_deck/) and re-typeset equations (equations/).

    python3 presentation_src/build_deck_canva.py
Also writes presentation_src/text_density.txt (per-slide word count and overflow check).
"""
import copy
from pathlib import Path

from fontTools.ttLib import TTFont
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = HERE / "canva_source"
A = HERE / "assets"
DG = HERE / "diagrams_deck"
EQ = HERE / "equations"
RF = ROOT / "results" / "figures"
IMG = SRC / "imgs"

W, H = 20.0, 11.25            # Canva 16:9 canvas, inches
L, R = 1.12, 18.2             # content edges (navy bar starts at 18.88)
CW = R - L
NAVY, BEIGE, CARD, MUTED, WHITE = "303870", "F4EDE2", "EAE0CF", "5E6797", "FFFFFF"
TF, BF, BB = "Agrandir Wide Bold", "Nunito", "Nunito Bold"
SYM = "Segoe UI Symbol"       # glyphs Nunito lacks (→ ✓)
EQ_SCALE = 3.0                # equation inches = px / 600 * EQ_SCALE  (same type size everywhere)

# ---------------------------------------------------------------- text measuring (real font metrics)
_FONTS = {}


def _font(name):
    f = {TF: "Agrandir_Wide_Bold", BF: "Nunito_Regular", BB: "Nunito_Bold"}.get(name, "Nunito_Regular")
    if f not in _FONTS:
        t = TTFont(SRC / "fonts_extracted" / f"{f}.ttf")
        _FONTS[f] = (t.getBestCmap(), t["hmtx"].metrics, t["head"].unitsPerEm)
    return _FONTS[f]


def text_w(s, name, size):
    cmap, hmtx, upm = _font(name)
    return sum(hmtx.get(cmap.get(ord(c), ".notdef"), (upm // 2, 0))[0] for c in s) / upm * size / 72


def n_lines(s, name, size, width):
    lines = 0
    for para in s.split("\n"):
        cur, n = 0.0, 1
        for word in para.split(" "):
            ww = text_w(word + " ", name, size)
            if cur + ww > width and cur > 0:
                n, cur = n + 1, ww
            else:
                cur += ww
        lines += n
    return lines


AUDIT = []   # (slide, label, needed_h, box_h)

# ---------------------------------------------------------------- primitives


def rgb(h):
    return RGBColor.from_string(h)


def set_font(run, name, size, color=NAVY, bold=None, italic=False, spacing=None, baseline=None):
    f = run.font
    f.name, f.size, f.italic = name, Pt(size), italic
    f.bold = (name in (TF, BB)) if bold is None else bold
    f.color.rgb = rgb(color)
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs", "a:sym"):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set("typeface", name)
    if spacing:
        rpr.set("spc", str(int(spacing * 100)))
    if baseline:
        rpr.set("baseline", str(baseline))


def runs_of(text):
    """'**bold** plain _{sub} ^{sup}' mini-markup -> [(text, style)]; also routes → ✓ to SYM font."""
    out, i, style = [], 0, ""
    buf = ""
    while i < len(text):
        if text.startswith("**", i):
            if buf:
                out.append((buf, style)); buf = ""
            style = "" if style == "b" else "b"; i += 2; continue
        if text[i] in "_^" and text[i + 1:i + 2] == "{":
            j = text.index("}", i)
            if buf:
                out.append((buf, style)); buf = ""
            out.append((text[i + 2:j], style + ("sub" if text[i] == "_" else "sup"))); i = j + 1; continue
        if text[i] in "→✓":
            if buf:
                out.append((buf, style)); buf = ""
            out.append((text[i], style + "sym")); i += 1; continue
        buf += text[i]; i += 1
    if buf:
        out.append((buf, style))
    return out


def plain(text):
    return "".join(t for t, _ in runs_of(text))


def textbox(s, x, y, w, h, paras, size=22, font=BF, color=NAVY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
            spacing=None, line=1.1, gap=0, bullet=False, label="text", italic=False, audit=True):
    """paras: str or list of str (mini-markup)."""
    paras = [paras] if isinstance(paras, str) else paras
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    ind = 0.38 if bullet else 0
    for k, ptxt in enumerate(paras):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        if gap and k:
            p.space_before = Pt(gap)
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(ind)))); pPr.set("indent", str(-int(Inches(ind))))
            bf = etree.SubElement(pPr, qn("a:buFont")); bf.set("typeface", BF)
            etree.SubElement(pPr, qn("a:buChar")).set("char", "•")
        for t, st in runs_of(ptxt):
            r = p.add_run(); r.text = t
            fn = BB if ("b" in st.replace("sub", "").replace("sup", "")) and font == BF else font
            if "sym" in st:
                fn = SYM
            set_font(r, fn, size, color, italic=italic, spacing=spacing,
                     baseline=-25000 if "sub" in st else (30000 if "sup" in st else None))
    if audit:
        need = sum(n_lines(plain(t), font, size, w - ind) for t in paras) * size * 1.2 * line / 72 \
            + gap * (len(paras) - 1) / 72
        AUDIT.append((CUR[0], label, plain(" ".join(paras))[:50], round(need, 2), round(h, 2)))
    return tb


def rect(s, x, y, w, h, fill=None, line=None, lw=2.0, radius=None, name=None):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                             Inches(x), Inches(y), Inches(w), Inches(h))
    st = shp._element.find(qn("p:style"))
    if st is not None:
        shp._element.remove(st)
    if radius:
        shp.adjustments[0] = radius
    if fill:
        shp.fill.solid(); shp.fill.fore_color.rgb = rgb(fill)
    else:
        shp.fill.background()
    if line:
        shp.line.color.rgb = rgb(line); shp.line.width = Pt(lw)
    else:
        shp.line.fill.background()
    if name:
        shp.name = name
    return shp


def pill(s, x, y, w, h, text, size=24, align=PP_ALIGN.CENTER, bold=False):
    rect(s, x, y, w, h, None, NAVY, 3.0, radius=0.5, name="Pill")
    textbox(s, x + 0.3, y, w - 0.6, h, text, size, BB if bold else BF, align=align, anchor=MSO_ANCHOR.MIDDLE,
            label="pill")


def picture(s, path, x, y, w, h, card=False, pad=0.18, caption=None, cap_size=16, align="center"):
    """Fit image into the box keeping aspect; optional white rounded card and caption under it."""
    path = Path(path)
    cap_h = 0.45 if caption else 0
    iw, ih = Image.open(path).size
    if card:
        bx, by, bw, bh = x + pad, y + pad, w - 2 * pad, h - 2 * pad - cap_h
    else:
        bx, by, bw, bh = x, y, w, h - cap_h
    k = min(bw / iw, bh / ih)
    pw, ph = iw * k, ih * k
    px = bx + (bw - pw) / 2 if align == "center" else bx
    py = by + (bh - ph) / 2
    if card:
        rect(s, x, y, w, h, WHITE, radius=0.04, name="Figure card")
    s.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    if caption:
        textbox(s, x, y + h - cap_h - (0.05 if card else -0.05), w, cap_h, caption, cap_size, BF, MUTED,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, label="caption", italic=True)
    return pw, ph


def equation(s, name, x, y, w=None, h=None, center=True):
    """Place a re-typeset equation at the deck-wide scale (shrunk only if it would not fit)."""
    iw, ih = Image.open(EQ / f"{name}.png").size
    ew, eh = iw / 600 * EQ_SCALE, ih / 600 * EQ_SCALE
    k = min(1.0, (w / ew) if w else 1.0, (h / eh) if h else 1.0)
    ew, eh = ew * k, eh * k
    px = x + ((w - ew) / 2 if (center and w) else 0)
    py = y + ((h - eh) / 2 if h else 0)
    s.shapes.add_picture(str(EQ / f"{name}.png"), Inches(px), Inches(py), Inches(ew), Inches(eh))
    return ew, eh


def stat(s, x, y, w, h, number, label, dark=False, nsize=44, lsize=18):
    rect(s, x, y, w, h, NAVY if dark else CARD, radius=0.12, name="Stat card")
    fg = BEIGE if dark else NAVY
    textbox(s, x + 0.2, y + 0.15, w - 0.4, h * 0.55, number, nsize, TF, fg, align=PP_ALIGN.CENTER,
            anchor=MSO_ANCHOR.BOTTOM, label="stat")
    textbox(s, x + 0.25, y + h * 0.62, w - 0.5, h * 0.33, label, lsize, BF, fg, align=PP_ALIGN.CENTER,
            label="stat label")


def note(s, x, y, w, h, text, size=21, head=None):
    rect(s, x, y, w, h, CARD, radius=0.08, name="Note card")
    if head:
        textbox(s, x + 0.35, y + 0.22, w - 0.7, 0.45, head, 18, BB, spacing=2, label="note head")
        textbox(s, x + 0.35, y + 0.75, w - 0.7, h - 0.95, text, size, label="note")
    else:
        textbox(s, x + 0.35, y + 0.12, w - 0.7, h - 0.24, text, size, anchor=MSO_ANCHOR.MIDDLE, label="note")


def table(s, rows, x, y, w, col_w, size=18, row_h=0.5, bold_rows=(), center_from=1):
    nr, nc = len(rows), len(rows[0])
    gt = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    tbl = gt.table
    tblPr = tbl._tbl.tblPr
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"
    tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Inches(cw)
    for r in range(nr):
        tbl.rows[r].height = Inches(row_h)
        for c in range(nc):
            cell = tbl.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.12)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(NAVY if r == 0 else (CARD if r % 2 == 0 else "F9F5EE"))
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c < center_from else PP_ALIGN.CENTER
            for t, st in runs_of(str(rows[r][c])):
                run = p.add_run(); run.text = t
                bold = r == 0 or r in bold_rows
                set_font(run, SYM if "sym" in st else (BB if bold else BF), size, BEIGE if r == 0 else NAVY)
            tcPr = cell._tc.get_or_add_tcPr()
            for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
                ln = etree.SubElement(tcPr, qn(tag), w="0")
                etree.SubElement(ln, qn("a:noFill"))
    return gt


# ---------------------------------------------------------------- deck scaffolding
prs = Presentation(str(SRC / "template_blue_beige.pptx"))
TPL = list(prs.slides)
BAR = copy.deepcopy([sh for sh in TPL[0].shapes if sh.name == "Group 2"][0]._element)
BLANK = TPL[0].slide_layout
NOTES = [s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
         for s in Presentation(str(SRC / "Presentation_canva_latest.pptx")).slides]
NOTES[7] = NOTES[7] + " " + NOTES.pop(8)   # baseline slides 8 + 9 merged into one
CUR = [0]
N_TOTAL = 40


def new_slide(numbered=True):
    s = prs.slides.add_slide(BLANK)
    CUR[0] = len(prs.slides) - len(TPL)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = rgb(BEIGE)
    s.shapes._spTree.append(copy.deepcopy(BAR))
    if NOTES[CUR[0] - 1]:
        s.notes_slide.notes_text_frame.text = NOTES[CUR[0] - 1]
    if numbered:
        textbox(s, R - 2.0, 10.55, 2.0, 0.4, f"{CUR[0]} / {N_TOTAL}", 14, BF, MUTED, align=PP_ALIGN.RIGHT,
                label="page", audit=False)
    return s


def content(title, section):
    s = new_slide()
    textbox(s, L, 0.5, CW, 0.4, section.upper(), 16, BB, MUTED, spacing=3, label="section")
    textbox(s, L, 0.95, CW, 1.4, title.upper(), 40, TF, line=1.0, label="title")
    return s


def credit(s, text):
    textbox(s, L, 10.5, CW - 2.4, 0.5, "* " + text, 13, BF, MUTED, label="credit")


def divider(numeral, title, subtitle):
    s = new_slide()
    pill(s, W / 2 - 0.7 - 1.6, 3.05, 3.2, 0.85, f"PART {numeral}", 22, bold=True)
    size = 72 if text_w(title.upper(), TF, 72) < CW - 0.5 else 58
    textbox(s, L, 4.15, CW - 0.1, 1.7, title.upper(), size, TF, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            label="divider title")
    textbox(s, L + 1.5, 6.05, CW - 3.0, 1.0, subtitle, 26, BF, align=PP_ALIGN.CENTER, label="divider sub")
    return s


# ================================================================ 1  title
s = new_slide(numbered=False)
textbox(s, L, 0.9, 14, 0.45, "INDIAN INSTITUTE OF TECHNOLOGY BHILAI", 22, BB, spacing=2.5)
textbox(s, L, 1.4, 14, 0.45, "Department of Computer Science and Engineering", 22, BF)
pill(s, L, 2.55, 9.4, 0.85, "B.TECH PROJECT  ·  FINAL PRESENTATION", 22)
textbox(s, L, 3.65, 16, 1.9, "TERAMOVE", 100, TF, label="title")
textbox(s, L, 5.6, 15.5, 1.3, "Context-aware reconfiguration of indoor THz access points with a four-tier "
        "hierarchical PSO", 30, BF, line=1.05)
textbox(s, L, 7.55, 8, 0.4, "PRESENTED BY", 17, BB, MUTED, spacing=2.5)
textbox(s, L, 7.95, 16, 0.5, "Ashish Ranjan (12340370)    ·    Arpit Bhomia (12340340)", 26, BF)
textbox(s, L, 8.85, 8, 0.4, "SUPERVISOR", 17, BB, MUTED, spacing=2.5)
textbox(s, L, 9.25, 16, 0.5, "Dr. Anand M. Baswade    ·    December 2026", 26, BF)

# ================================================================ 2  outline
s = new_slide()
textbox(s, L, 0.5, CW, 0.4, "CONTENTS", 16, BB, MUTED, spacing=3, label="section")
textbox(s, L, 0.95, CW, 1.4, "OUTLINE", 40, TF, label="title")
items = [("I", "Problem", "why crowds break THz links"), ("II", "Baseline", "the MILP placement we start from"),
         ("III", "Related work", "what exists, what is missing"), ("IV", "Problem formulation", "model and goal"),
         ("V", "TeraMove", "four tiers, HPSO, greedy seed, Hungarian"), ("VI", "Simulation", "setup and experiments"),
         ("VII", "Results", "what each tier buys and costs"), ("VIII", "Conclusion", "limits and next steps")]
for i, (num, t, sub) in enumerate(items):
    x, y = L + (i // 4) * 8.75, 2.55 + (i % 4) * 1.95
    pill(s, x, y, 7.9, 0.88, f"{num}.   {t}", 26, align=PP_ALIGN.LEFT)
    textbox(s, x + 0.35, y + 0.98, 7.4, 0.45, sub, 19, BF, MUTED, label="outline sub")

# ================================================================ I problem
divider("I", "The Problem", "Why a fixed THz layout fails when people gather")

s = content("What is THz and why is it needed in communication", "I · Problem")
textbox(s, L, 2.75, 6.4, 7.2, "A terahertz (THz) is a unit of frequency equal to one trillion hertz (10^{12} Hz), "
        "and in communications it refers to electromagnetic waves roughly spanning 0.1 to 10 THz (between "
        "microwaves and infrared light) needed to unlock massive bandwidth for ultra-fast, low-latency wireless "
        "links beyond what lower frequency bands can deliver", 26, line=1.15, label="body")
picture(s, DG / "d_spectrum.png", 7.9, 3.2, 10.3, 4.6, card=True, pad=0.35)
credit(s, "Band ranges: Akyildiz et al., Physical Communication 2014; Rappaport et al., IEEE Access 2019")

s = content("Advantages and limitations of THz communication", "I · Problem")
cols = [("ADVANTAGES", ["**Ultra-wide bandwidth:** enables multi-gigabit to terabit-per-second data rates.",
                        "**Ultra-low latency:** near-instantaneous transmission for real-time applications.",
                        "**High directionality and security:** narrow pencil beams reduce interference and lower "
                        "eavesdropping risk.",
                        "**Joint sensing and imaging:** high spatial resolution lets signals map surroundings while "
                        "transmitting data."]),
        ("LIMITATIONS", ["**Severe path loss:** high frequencies lose signal strength rapidly over distance.",
                         "**Atmospheric absorption:** water vapor and oxygen strongly absorb THz waves, limiting "
                         "outdoor range.",
                         "**Line-of-sight sensitivity:** signals struggle to penetrate walls, foliage, or human bodies.",
                         "**Precise beam alignment:** ultra-narrow beams demand continuous, high-accuracy tracking to "
                         "avoid link drops."])]
for i, (head, pts) in enumerate(cols):
    x = L + i * 8.65
    rect(s, x, 2.6, 8.4, 7.6, CARD, radius=0.05)
    pill(s, x + 0.4, 2.9, 3.6, 0.75, head, 20, bold=True)
    textbox(s, x + 0.4, 3.95, 7.6, 6.1, pts, 23, bullet=True, gap=16, line=1.1, label="body")
credit(s, "Band ranges: Akyildiz et al., Physical Communication 2014; Rappaport et al., IEEE Access 2019")

s = content("Problem we are addressing – people are the obstacle", "I · Problem")
img = Image.open(A / "crowd_terminal_colour.jpg")
pic_w, pic_h = 8.9, 7.3                       # crop photo to the box (centre crop)
k = max(pic_w / img.width, pic_h / img.height)
cw_, ch_ = pic_w / k / img.width, pic_h / k / img.height
p = s.shapes.add_picture(str(A / "crowd_terminal_colour.jpg"), Inches(L), Inches(2.6), Inches(pic_w), Inches(pic_h))
p.crop_left = p.crop_right = (1 - cw_) / 2
p.crop_top = p.crop_bottom = (1 - ch_) / 2
stat(s, 10.45, 2.6, 7.75, 2.4, "≈ 20 dB", "extra loss from one human body*", dark=True, nsize=54, lsize=20)
textbox(s, 10.45, 5.45, 7.75, 4.4, ["A single person in the beam can cut the link",
                                    "Crowds form, move and leave all day",
                                    "A layout planned for an empty floor loses more than half of its coverage "
                                    "under a crowd"], 23, bullet=True, gap=14, label="body")
credit(s, "Body loss: Bilgin et al., IEEE ICC Workshops 2019.  Photo: Larry D. Moore, CC BY 4.0, via Wikimedia "
          "Commons")

# ================================================================ II baseline
divider("II", "Research Work Before This", "The MILP placement study we build on")

s = content("Baseline: MILP placement of THz APs", "II · Baseline")
picture(s, A / "paper_thz_sinr_heatmap.png", L, 2.55, 8.4, 5.6, card=True,
        caption="MILP placement: 14 APs, 100% coverage of the empty floor")
picture(s, A / "paper_fig2d_sinr_before.png", L + 8.68, 2.55, 8.4, 5.6, card=True,
        caption="Same layout in a dynamic human scenario: SINR degrades")
textbox(s, L, 8.45, 11.5, 1.85, ["MILP picks AP positions, heights (2–3 m) and directions so every user reaches "
                                 "5 dB SINR with the fewest APs",
                                 "With people moving through the floor, bodies block the line of sight: SINR "
                                 "collapses and coverage degrades to **44.0%**"], 20, bullet=True, gap=8,
        label="body")
stat(s, 12.95, 8.45, 5.25, 1.85, "44.0%", "coverage left under a crowd", dark=True, nsize=40, lsize=17)
credit(s, "MILP solved with HiGHS to a 1% optimality gap (prior MILP study, IIT Bhilai)")

# ================================================================ III related
divider("III", "Related Work", "Placement, swarms, movable radios and sensing")

s = content("Related work", "III · Related work")
rows = [["Work", "Idea", "THz", "Beams", "Moves", "Crowd"],
        ["Baswade et al. 2018", "MILP base-station placement", "–", "–", "–", "–"],
        ["Liu et al. 2022", "LoS coverage, many mmWave APs", "–", "✓", "–", "–"],
        ["Alzenad et al. 2017", "3D UAV base-station placement", "–", "–", "✓", "–"],
        ["Murakami et al. 2018", "Movable indoor WLAN APs", "–", "–", "✓", "–"],
        ["Charan et al. 2021", "Vision-based blockage prediction", "✓", "–", "–", "✓"],
        ["MILP baseline", "Minimum-AP 3D THz placement", "✓", "✓", "–", "–"],
        ["TeraMove (ours)", "Escalating beams → height → 3D move", "✓", "✓", "✓", "✓"]]
table(s, rows, L, 2.6, CW, [4.1, 6.98, 1.5, 1.5, 1.5, 1.5], size=19, row_h=0.72, bold_rows=(7,), center_from=2)
note(s, L, 8.65, CW, 1.25, "No earlier work escalates from beams to height to full 3D moves of indoor THz APs, "
     "driven by the crowd map.", 21)
credit(s, "References listed on the last slides and in Chapter 3 of the report")

# ================================================================ IV formulation
divider("IV", "Problem Formulation", "How the simulator sees the floor")


def eq_card(s, x, y, w, h, label, eq):
    rect(s, x, y, w, h, CARD, radius=0.06)
    textbox(s, x + 0.4, y + 0.3, w - 0.8, 0.5, label, 22, BB, label="eq label")
    equation(s, eq, x + 0.4, y + 0.9, w - 0.8, h - 1.1)


s = content("Problem formulation", "IV · Formulation")
eq_card(s, L, 2.6, CW, 3.6, "1)  Path loss in line of sight", "eq_pathloss")
eq_card(s, L, 6.5, CW, 3.6, "2)  Shows the path from router to cell", "eq_raypath")

s = content("Problem formulation", "IV · Formulation")
eq_card(s, L, 2.6, 8.4, 3.3, "3)  The expected dynamic blockage loss", "eq_blockage")
eq_card(s, L + 8.68, 2.6, 8.4, 3.3, "4)  The transmit gain", "eq_gain")
eq_card(s, L, 6.2, CW, 3.6, "5)  The received power (in W)", "eq_rxpower")

s = content("System model", "IV · Formulation")
picture(s, DG / "d_blockage.png", L, 2.6, 11.0, 4.9, card=True, pad=0.3)
rect(s, 12.45, 2.6, 5.75, 4.9, CARD, radius=0.06)
pill(s, 12.8, 2.9, 2.6, 0.72, "GOAL", 20, bold=True)
textbox(s, 12.8, 3.9, 5.1, 3.5, ["Loss = free space + absorption + walls + people",
                                 "**Covered if SINR ≥ 5 dB in that grid**", "**Coverage counts people**",
                                 "**Minimum cost to the system**"], 20, bullet=True, gap=8, label="body")
textbox(s, L, 7.85, CW, 1.9, ["SINR = signal of serving AP  ÷  (noise + signals of all other APs)",
                              "Coverage = people in cells with SINR ≥ 5 dB  ÷  all people"], 23, gap=14,
        label="body")
credit(s, "Absorption 6.68 dB/km at 300 GHz: ITU-R P.676-13 (2022).  Body loss 20 dB: Bilgin et al. 2019")

# ================================================================ V TeraMove
divider("V", "TeraMove", "Four tiers, a tier-constrained swarm, a greedy seed and Hungarian matching")

s = content("TeraMove overview", "V · Proposed framework")
picture(s, DG / "d_overview.png", L, 2.7, CW, 7.3, card=True, pad=0.4)
credit(s, "Point cloud: Daniel L. Lu, CC BY 4.0, via Wikimedia Commons.  LiDAR people tracking: Yoon et al. 2020; "
          "Romero-González et al. 2017")

s = content("Proposed MILP formulation", "V · Proposed framework")
for i, (txt, eq) in enumerate([("The primary objective is to minimize the total number of APs deployed",
                                "eq_milp_obj"),
                               ("Ensures that each target sub-region is associated with exactly one deployed AP",
                                "eq_milp_assoc")]):
    x = L + i * 8.68
    rect(s, x, 2.6, 8.4, 7.4, CARD, radius=0.05)
    textbox(s, x + 0.45, 2.95, 7.5, 1.4, txt, 25, label="body")
    equation(s, eq, x + 0.45, 4.6, 7.5, 4.8)

s = content("Proposed MILP formulation", "V · Proposed framework")
rect(s, L, 2.6, CW, 3.3, CARD, radius=0.06)
textbox(s, L + 0.45, 2.9, CW - 0.9, 1.0, "Counts the total number of sub-regions u (from the set of all "
        "sub-regions U) that are successfully connected/associated with an access point", 22, label="body")
equation(s, "eq_milp_cov", L + 0.45, 4.0, CW - 0.9, 1.7)
rect(s, L, 6.2, CW, 3.9, CARD, radius=0.06)
textbox(s, L + 0.45, 6.5, CW - 0.9, 0.5, "Enforces the minimum SINR in each sub-region", 22, label="body")
equation(s, "eq_milp_sinr", L + 0.45, 7.2, CW - 0.9, 2.7)

s = content("Context acquisition", "V · Proposed framework")
textbox(s, L, 2.75, CW, 0.6, "The human density score D_{h}(c) ∈ [0, 1] for a specific vertical column is "
        "calculated as:", 24, label="body")
rect(s, L + 2.5, 3.75, CW - 5.0, 2.9, CARD, radius=0.08)
equation(s, "eq_density", L + 2.5, 3.75, CW - 5.0, 2.9)
textbox(s, L, 7.15, CW, 1.6, "N_{dyn}(c) is the number of dynamic LiDAR points detected in the vertical column "
        "at cell c and N_{max} represents the maximum number of such points in the cell", 24, line=1.15,
        label="body")

s = content("4-tier cascading optimization architecture", "V · Proposed framework")
picture(s, DG / "d_cascade.png", L, 2.55, 7.2, 7.75, card=True, pad=0.25)
textbox(s, 9.0, 3.0, 9.2, 6.5, ["Stop at the first tier that meets the target",
                                "A tier never returns a worse layout: the current layout is always one of its "
                                "particles",
                                "After Tiers 3 and 4, Hungarian matching assigns APs to new spots"], 24,
        bullet=True, gap=20, label="body")

s = content("Four tiers: cheapest change first", "V · Proposed framework")
picture(s, DG / "d_ladder.png", L, 2.6, CW, 5.9, card=True, pad=0.35)
note(s, L, 8.85, CW, 1.25, "Each tier starts from the previous result and stops as soon as coverage ≥ 90%.", 22)

s = content("HPSO: how it works", "V · Proposed framework")
picture(s, DG / "d_particle.png", L, 2.6, 11.2, 4.1, card=True, pad=0.3)
picture(s, DG / "d_pso.png", 12.65, 2.6, 5.55, 7.7, card=True, pad=0.25)
textbox(s, L, 7.0, 11.2, 0.6, "F = 0.4 · cells + 0.6 · people + bonus − 0.25 · movement − 0.3 · clustering", 21,
        BB, label="body")
textbox(s, L, 7.75, 11.2, 2.5, ["Particle = all 14 APs × (x, y, z, azimuth, beamwidth)",
                                "Locked dimensions get zero velocity", "S = 50 particles, T = 20 iterations per tier"],
        21, bullet=True, gap=8, label="body")

s = content("HPSO: fitness function", "V · Proposed framework")
rect(s, L, 2.6, 10.9, 7.5, CARD, radius=0.05)
equation(s, "eq_fitness", L + 0.4, 2.85, 10.1, 1.3)
equation(s, "eq_move", L + 0.4, 4.35, 10.1, 2.4)
equation(s, "eq_cluster", L + 0.4, 6.95, 10.1, 2.9)
textbox(s, 12.4, 2.9, 5.8, 7.0, ["**M** represents penalizes physical displacement",
                                 "**C_{p}** prevents APs from clustering too closely",
                                 "**R_{cell}** is the proportion of cells meeting the SINR threshold",
                                 "**R_{density}** is the covered human density ratio"], 22, bullet=True, gap=18,
        label="body")

s = content("Hungarian matching: move as little as possible", "V · Proposed framework")
picture(s, DG / "d_hungarian.png", L, 2.6, CW, 5.2, card=True, pad=0.35)
rect(s, L + 3.5, 8.1, CW - 7.0, 2.0, CARD, radius=0.1)
equation(s, "eq_hungarian", L + 3.5, 8.1, CW - 7.0, 2.0)

# ================================================================ VI simulation
divider("VI", "Simulation", "Setup, experiments and implementation")

s = content("Simulation setup", "VI · Simulation")
rows = [["Parameter", "Value"], ["Floor", "IIT Bhilai engg. floor, 32 × 20 × 3 m"],
        ["Frequency / bandwidth", "300 GHz / 10 GHz"], ["Transmit power", "20 dBm"],
        ["Beamwidths", "30° – 120° (6 values)"], ["Heights", "2.0 – 3.0 m, 0.2 m steps"],
        ["SINR threshold / target", "5 dB / 90%"], ["Body loss, head height", "20 dB, 1.6 m"],
        ["Actuator speed", "0.2 m/s"]]
table(s, rows, L, 2.6, 9.6, [4.2, 5.4], size=19, row_h=0.8)
picture(s, A / "paper_fig2c_density.png", 11.2, 2.6, 7.0, 4.9, card=True,
        caption="A synthetic crowd: 9 clusters of radius 2 m")
textbox(s, 11.2, 7.85, 7.0, 2.3, ["Python + Numba, 30 random seeds per experiment", "Mean ± 95% CI, Wilcoxon tests"],
        21, bullet=True, gap=10, label="body")
credit(s, "Absorption: ITU-R P.676-13.  SINR threshold for low-order THz modulation: Akyildiz et al. 2014")

s = content("App developed", "VI · Simulation")
for i, f in enumerate(["s28_0.png", "s28_1.png"]):
    picture(s, IMG / f, 4.2 + i * 5.6, 2.45, 4.6, 7.95)

# ================================================================ VII results
divider("VII", "Results", "What each tier buys, and what it costs")

s = content("Beams and heights barely help; moving does", "VII · Results")
picture(s, RF / "fig_tiers.png", L, 2.55, CW, 4.65, card=True)
rows = [["Tier", "Coverage (%)", "Displ. (m)", "Actuation (s)", "Adjustment type"],
        ["Baseline", "44.0 ± 3.2", "0.0", "0", "None"],
        ["Tier 2", "48.3 ± 3.2 (+4.3)", "0.0", "0", "Electronic (beam steering)"],
        ["Tier 3", "50.8 ± 3.1 (+2.5)", "1.4", "2.9", "Minor physical (Z-axis)"],
        ["Tier 4", "99.0 ± 0.4 (+48.2)", "83.5", "73.8", "Full 3D repositioning"]]
table(s, rows, L, 7.45, CW, [2.2, 4.0, 2.4, 2.7, 5.78], size=18, row_h=0.56, bold_rows=(4,))

s = content("The cost of moving, and how we cut it", "VII · Results")
picture(s, RF / "fig_hungarian.png", L, 2.7, 8.4, 7.4, card=True)
picture(s, RF / "fig_runtime.png", L + 8.68, 2.7, 8.4, 7.4, card=True)

s = content("Over three crowd shifts", "VII · Results")
picture(s, RF / "fig_temporal.png", L, 2.6, 12.2, 5.6, card=True)
note(s, L, 8.5, 12.2, 1.6, "A layout tuned for one crowd can be worse than the original for the next: adapt every "
     "time.", 21)
for i, (n, lab) in enumerate([("98.9%", "TeraMove mean"), ("59.8%", "standard PSO"), ("61.5%", "genetic algorithm")]):
    stat(s, 13.65, 2.6 + i * 2.55, 4.55, 2.3, n, lab, dark=(i == 0))

s = content("Against other optimizers, all crowd sizes", "VII · Results")
picture(s, A / "paper_fig3_coverage_density.png", L + 2.5, 2.6, CW - 5.0, 7.55, card=True, pad=0.3)

s = content("Coverage versus movement", "VII · Results")
picture(s, RF / "fig_tradeoff.png", L, 2.6, 10.4, 7.5, card=True)
textbox(s, 12.0, 3.0, 6.2, 6.5, ["Cheap methods sit bottom-left and never reach 90%", "Only TeraMove reaches the target",
                                 "Its extra movement (≈ 102 m per event) buys ≈ 35 pp over PSO"], 24, bullet=True,
        gap=20, label="body")

s = content("One adaptation, start to end", "VII · Results")
steps = [("paper_fig2a_aps_before.png", "(a) Step 1: Baseline AP positions"),
         ("paper_fig2b_sinr_prev.png", "(b) Step 2: Established stable SINR"),
         ("paper_fig2c_density.png", "(c) Step 3: New human density shifts"),
         ("paper_fig2d_sinr_before.png", "(d) Step 4: Blockage degrades SINR"),
         ("paper_fig2e_aps_after.png", "(e) Step 5: TeraMove repositions APs"),
         ("paper_fig2f_sinr_after.png", "(f) Step 6: SINR after adaptation")]
for i, (f, cap) in enumerate(steps):
    col, row = i // 2, i % 2
    picture(s, A / f, L + col * 5.78, 2.5 + row * 3.95, 5.52, 3.75, card=True, pad=0.12, caption=cap, cap_size=15)

# ================================================================ VIII conclusion
divider("VIII", "Conclusion", "Limits, next steps and summary")

s = content("Conclusion", "VIII · Conclusion")
for i, (n, lab) in enumerate([("44.0%", "coverage left by a crowd"), ("+6.8 pp", "beams + height only"),
                              ("99.0%", "with full repositioning")]):
    stat(s, L + i * 5.78, 2.6, 5.52, 2.4, n, lab, dark=(i == 2), nsize=50)
textbox(s, L, 5.55, CW, 4.6, ["Electronic adaptation saturates in dense crowds: the APs must move (Q1)",
                              "Movement costs ≈ 83.5 m; Hungarian matching cuts it by 20.5% (Q2)",
                              "98.9% over three crowd shifts vs ≈ 60% for flat PSO and GA",
                              "Delivered: simulator, tiered optimizer, evaluation pipeline, dashboard, paper"], 24,
        bullet=True, gap=14, label="body")

s = content("Limitations and future work", "VIII · Conclusion")
for i, (head, pts) in enumerate([("LIMITATIONS", ["Synthetic crowds, simulation only",
                                                  "≈ 80–90 m of movement per adaptation",
                                                  "Service while APs travel not modelled",
                                                  "All APs always at full power", "Association by strongest AP only"]),
                                 ("FUTURE WORK", ["Schedule moves so coverage never drops",
                                                  "Power control and sleep for idle APs",
                                                  "Rate-aware association and throughput",
                                                  "Predict crowds from footfall history",
                                                  "LiDAR recordings and a rail prototype"])]):
    x = L + i * 8.68
    rect(s, x, 2.6, 8.4, 7.5, NAVY if i else CARD, radius=0.05)
    fg = BEIGE if i else NAVY
    textbox(s, x + 0.45, 2.95, 7.5, 0.5, head, 20, BB, fg, spacing=2.5, label="head")
    textbox(s, x + 0.45, 3.85, 7.5, 6.0, pts, 27, BF, fg, bullet=True, gap=22, label="body")

s = content("References", "References")
refs = ["Akyildiz, Jornet, Han, “Terahertz band: next frontier for wireless communications,” Phys. Commun., 2014.",
        "Rappaport et al., “Wireless communications and applications above 100 GHz,” IEEE Access, 2019.",
        "Bilgin, Ramezani, Akan, “Human blockage model for indoor THz band communication,” IEEE ICC Workshops, 2019.",
        "ITU-R P.676-13, “Attenuation by atmospheric gases and related effects,” 2022.",
        "Baswade et al., “On placement of LAA/LTE-U base stations in HetNets,” ICDCN, 2018.",
        "Liu et al., “Maximizing LoS coverage for mmWave WLANs with multiple APs,” IEEE/ACM ToN, 2022.",
        "Kennedy, Eberhart, “Particle swarm optimization,” IEEE ICNN, 1995;  Shi, Eberhart, IEEE ICEC, 1998.",
        "Kuhn, “The Hungarian method for the assignment problem,” Naval Res. Logist. Q., 1955.",
        "Alzenad et al., “3-D placement of a UAV base station,” IEEE WCL, 2017;  Murakami et al., IEICE Trans., 2018.",
        "Charan et al., “Vision-aided 6G wireless communications,” IEEE TVT, 2021.",
        "Yoon et al., ICCAS 2020;  Romero-González et al., VISAPP 2017 (3D LiDAR people tracking).",
        "Images: Wikimedia Commons (Larry D. Moore, CC BY 4.0; Daniel L. Lu, CC BY 4.0)."]
textbox(s, L, 2.6, CW, 7.6, [f"[{i + 1}]  {r}" for i, r in enumerate(refs)], 20, gap=7, label="refs")


def closing(title, sub):
    s = new_slide(numbered=False)
    textbox(s, L, 0.9, 12, 0.5, "IIT Bhilai  ·  December 2026", 26, BF)
    textbox(s, L, 3.6, 16, 2.0, title, 100, TF, label="title")
    pill(s, L, 5.9, 8.6, 0.9, sub, 24)
    textbox(s, L, 9.25, 16, 0.5, "Ashish Ranjan  ·  Arpit Bhomia  ·  Supervisor: Dr. Anand M. Baswade", 24, BF)


closing("THANK YOU", "TeraMove  ·  B.Tech Project")
closing("ANY QUESTIONS", "Questions and discussion")

# ---------------------------------------------------------------- drop the 12 template sample slides
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:len(TPL)]:
    prs.part.drop_rel(sid.get(qn("r:id")))
    sldIdLst.remove(sid)
assert len(prs.slides) == N_TOTAL, len(prs.slides)

cp = prs.core_properties
cp.title, cp.author = "TeraMove: Context-Aware Reconfiguration of Indoor THz Access Points", "Ashish Ranjan, Arpit Bhomia"
prs.save(ROOT / "Presentation.pptx")

# ---------------------------------------------------------------- density / overflow report
from pptx import Presentation as _P  # word count straight from the saved file
out = []
for i, sl in enumerate(_P(str(ROOT / "Presentation.pptx")).slides, 1):
    txt = " ".join(sh.text_frame.text for sh in sl.shapes if sh.has_text_frame)
    txt += " " + " ".join(c.text for sh in sl.shapes if sh.has_table for r in sh.table.rows for c in r.cells)
    out.append(f"slide {i:2}: {len(txt.split()):4} words")
over = [f"slide {a:2} {b:14} needs {c:5.2f} in, box {d:5.2f} in : {t}" for a, b, t, c, d in AUDIT if c > d + 0.02]
Path(HERE / "text_density.txt").write_text("\n".join(out) + "\n\nOVERFLOW\n" + ("\n".join(over) or "none") + "\n")
print("saved", ROOT / "Presentation.pptx", "slides", N_TOTAL)
print("\n".join(over) or "no overflow")
