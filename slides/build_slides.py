"""
Build the final presentation (CS 398, 2026-12-08, 8 minutes) as a PowerPoint file.

Why this exists (2026-12-07):
    Every shape, word, chart and picture on every slide comes from this file, so the
    deck can be changed here and rebuilt. Nothing is a generated image: the graphs are
    drawn from slides/data.json (real answers of the API, see fetch_data.py) as
    ordinary PowerPoint circles and lines, the chart is a native chart, and the QR code
    is drawn as small squares. In PowerPoint every element can still be clicked,
    moved and recoloured; each has a name in the Selection Pane (Home > Arrange >
    Selection Pane).

How to change the deck:
    - A number: NUMBERS below. Each is used on every slide that shows it.
    - Words on a slide: the function for that slide (slide_1_title ... slide_9_thanks).
    - Colours and fonts: COLOR and FONT below.
    - The speaker notes (what to say, and when): NOTES at the bottom.
    Then: python slides/build_slides.py   ->   slides/VerseNet-final.pptx
    Note: rebuilding overwrites changes made by hand in PowerPoint.

Usage, from the project root:
    python slides/build_slides.py
    python slides/build_slides.py --render   # also export every slide as PNG through
                                             # PowerPoint (Windows), to look at them
"""
import argparse
import json
import math
import pathlib
import random
import sys

import qrcode
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Pt

HERE = pathlib.Path(__file__).parent
DATA = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
OUT = HERE / "VerseNet-final.pptx"
# John 3:16's counts, as the data (and the live demo) give them: never typed by hand
TOTAL = DATA["john316"]["totalCandidates"]
CAND = DATA["john316"]["candidates"]

# ---------------------------------------------------------------- what the deck says

NUMBERS = {
    "nodes": "43,912",
    "relationships": "433,245",
    "cross_refs": "343,555",
    "cross_refs_goal": "256,000+",
    "import_time": "7 s",
    "focus_local": "0.05 s",
    "focus_online": "0.96 s",
    "people": 3060, "places": 1217, "events": 409,
    # "Does every node show something?" (report, Evaluation): nodes shown per graph
    "shows": {            # 1–2 nodes, 3–6, 7 or more   (none shows nothing)
        "People": (228, 1797, 1035),
        "Places": (303, 651, 263),
        "Events": (0, 108, 301),
    },
    "people_pairs_joined": "46%",
}
SITE = "https://versenet-657723931017.us-central1.run.app"
SITE_SHORT = "versenet-657723931017.us-central1.run.app"
REPO = "github.com/Martin0101010101/VerseNet"
PRESENTER = "Xuchen (Martin) Liu"
ADVISOR = "Professor Araújo"
DATE = "December 8, 2026"

# ---------------------------------------------------------------- look

# The reader's own colours (read.html), so the slides look like the site.
COLOR = {
    "ink": "2B2622", "ink2": "5D554B", "muted": "8F8576", "line": "E3DAC8",
    "white": "FFFFFF", "paper": "F7F3EA", "panel": "FCFAF4",
    "accent": "7A2E2E", "accent_tint": "F4E9E6",
    "verse": "3D5A80", "person": "B5532A", "place": "4F7A4A", "event": "A37A1F",
    "verse_tint": "E8EDF3",
    "dark": "2B2622", "dark_panel": "3A332D", "dark_text": "E9E2D6",
    "spoke": "CFC6B6",
}
FONT = {"head": "Cambria", "body": "Calibri"}
TYPE_COLOR = {"verse": "verse", "person": "person", "place": "place", "event": "event"}

W, H = 13.333, 7.5          # inches, 16:9
EMU = 914400


def E(inches):
    return Emu(int(round(inches * EMU)))


def rgb(name):
    return RGBColor.from_string(COLOR.get(name, name))


# ---------------------------------------------------------------- drawing helpers

def text(shapes, x, y, w, h, paras, size=14, color="ink", bold=False, font="body",
         align="left", anchor="top", italic=False, name=None, spacing=0):
    """A text box. paras: a string, or a list of paragraphs; a paragraph is a string
    or a list of runs; a run is a string or a dict (text, size, color, bold, italic, font)."""
    tb = shapes.add_textbox(E(x), E(y), E(w), E(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
                          "bottom": MSO_ANCHOR.BOTTOM}[anchor]
    fill_text(tf, paras, size, color, bold, font, align, italic, spacing)
    return tb


def fill_text(tf, paras, size=14, color="ink", bold=False, font="body", align="left",
              italic=False, spacing=0):
    if isinstance(paras, str):
        paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                       "right": PP_ALIGN.RIGHT}[align]
        if spacing and i < len(paras) - 1:
            p.space_after = Pt(spacing)
        for run in ([para] if isinstance(para, (str, dict)) else para):
            r = run if isinstance(run, dict) else {"text": run}
            rr = p.add_run()
            rr.text = r["text"]
            f = rr.font
            f.size = Pt(r.get("size", size))
            f.bold = r.get("bold", bold)
            f.italic = r.get("italic", italic)
            f.name = FONT[r.get("font", font)]
            f.color.rgb = rgb(r.get("color", color))


def box(shapes, x, y, w, h, fill="panel", line=None, shape=MSO_SHAPE.RECTANGLE,
        name=None, radius=None):
    s = shapes.add_shape(shape, E(x), E(y), E(w), E(h))
    if name:
        s.name = name
    s.shadow.inherit = False
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    tf = s.text_frame
    tf.margin_left = tf.margin_right = E(0.05)
    tf.margin_top = tf.margin_bottom = 0
    return s


def dot(shapes, cx, cy, d, fill, line=None, name=None):
    return box(shapes, cx - d / 2, cy - d / 2, d, d, fill, line, MSO_SHAPE.OVAL, name)


def drop_style(shape):
    """Remove the theme style python-pptx gives lines (its effect is a shadow)."""
    st = shape._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if st is not None:
        shape._element.remove(st)


def seg(shapes, x1, y1, x2, y2, color="spoke", width=0.75, name=None):
    c = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, E(x1), E(y1), E(x2), E(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(width)
    drop_style(c)
    if name:
        c.name = name
    return c


def polyline(shapes, points, color="spoke", width=0.75, name=None):
    """A curve as a freeform of short straight pieces: still an editable shape."""
    fb = shapes.build_freeform(E(points[0][0]), E(points[0][1]), scale=1.0)
    fb.add_line_segments([(E(x), E(y)) for x, y in points[1:]], close=False)
    s = fb.convert_to_shape()
    s.fill.background()
    s.line.color.rgb = rgb(color)
    s.line.width = Pt(width)
    s.shadow.inherit = False
    drop_style(s)
    if name:
        s.name = name
    return s


def arrow(shapes, x, y, w, h, fill="muted", name=None):
    return box(shapes, x, y, w, h, fill, None, MSO_SHAPE.RIGHT_ARROW, name)


def new_slide(prs, dark=False):
    s = prs.slides.add_slide(prs.slide_layouts[6])      # blank
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb("dark" if dark else "white")
    return s


def title(slide, words, sub=None):
    text(slide.shapes, 0.6, 0.42, 12.1, 0.75, words, size=34, bold=True, font="head",
         name="Title")
    if sub:
        text(slide.shapes, 0.6, 1.12, 12.1, 0.4, sub, size=16, color="ink2", name="Subtitle")


def page_number(slide, n, dark=False):
    text(slide.shapes, W - 1.6, H - 0.42, 1.1, 0.25, f"{n} / 9", size=10,
         color="muted", align="right", name="Page number")


# ---------------------------------------------------------------- data helpers

BOOKS = ("Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh "
         "Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic "
         "Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil "
         "Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John "
         "Jude Rev").split()
BOOK_NAME = {"Matt": "Matthew", "Rom": "Romans", "Ps": "Psalm", "1John": "1 John",
             "Gen": "Genesis", "Isa": "Isaiah", "Heb": "Hebrews", "Eph": "Ephesians"}


def pretty(osis):
    """'1John.4.9' -> '1 John 4:9'"""
    parts = osis.split(".")
    book = BOOK_NAME.get(parts[0], parts[0])
    return f"{book} {parts[1]}:{parts[2]}" if len(parts) == 3 else osis


def short_reason(node):
    r = node["reason"] or ""
    if r.startswith("Not named"):
        return "Not named here, but in the scene"
    return r


def node_label(node):
    return pretty(node["id"]) if node["type"] == "verse" else node["label"]


# ---------------------------------------------------------------- reusable pictures

def draw_chosen(shapes, cx, cy, radius, d, labels=True, label_w=1.85, center_d=None,
                light=False):
    """The nine nodes VerseNet chooses for John 3:16, around the verse, with the lines
    among them, as the reader draws them. Returns the group shape."""
    g = shapes.add_group_shape()
    g.name = "Focus graph of John 3:16 (9 chosen)"
    nodes = DATA["john316"]["chosen"]
    order = sorted(nodes, key=lambda n: ["cross_ref", "event", "person"].index(n["group"])
                   if n["group"] in ("cross_ref", "event", "person") else 9)
    pos = {}
    for i, n in enumerate(order):
        a = -math.pi / 2 + 2 * math.pi * i / len(order)
        pos[f"{n['type']}:{n['id']}"] = (cx + radius * math.cos(a), cy + radius * math.sin(a), a)
    for key, (x, y, _) in pos.items():                       # spokes from the verse
        seg(g.shapes, cx, cy, x, y, "spoke", 1.0)
    for l in DATA["john316"]["links"]:                       # lines among the chosen
        if l["source"] in pos and l["target"] in pos:
            (x1, y1, _), (x2, y2, _) = pos[l["source"]], pos[l["target"]]
            seg(g.shapes, x1, y1, x2, y2, "line" if not light else "dark_panel", 0.75)
    cd = center_d or d * 1.9
    c = dot(g.shapes, cx, cy, cd, "accent", name="John 3:16")
    if labels:
        c.text_frame.word_wrap = True
        fill_text(c.text_frame, "John 3:16", size=12, color="white", bold=True, align="center")
        c.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for n in order:
        x, y, a = pos[f"{n['type']}:{n['id']}"]
        dot(g.shapes, x, y, d, TYPE_COLOR[n["type"]], "white", name=node_label(n))
        if not labels:
            continue
        cos, sin = math.cos(a), math.sin(a)
        lh = 0.5
        if cos > 0.15:
            lx, ly, al = x + d / 2 + 0.08, y - lh / 2, "left"
        elif cos < -0.15:
            lx, ly, al = x - d / 2 - 0.08 - label_w, y - lh / 2, "right"
        else:
            lx, al = x - label_w / 2, "center"
            ly = y - d / 2 - lh - 0.04 if sin < 0 else y + d / 2 + 0.04
        text(g.shapes, lx, ly, label_w, lh,
             [[{"text": node_label(n), "bold": True, "color": TYPE_COLOR[n["type"]],
                "size": 13}],
              [{"text": short_reason(n), "size": 10.5, "color": "ink2"}]],
             align=al, anchor="middle", name=f"Label {node_label(n)}")
    return g


def draw_everything(shapes, cx, cy, rmin, rmax):
    """Every candidate of John 3:16: each cross-referenced verse placed by its book's
    order around the circle (Genesis at the top, clockwise), stronger links nearer;
    plus the people and the event."""
    g = shapes.add_group_shape()
    g.name = "Every candidate of John 3:16"
    best = {}
    for c in DATA["john316"]["everyCrossRef"]:
        best[c["osisRef"]] = max(best.get(c["osisRef"], 0), c["votes"])
    top = math.log(max(best.values()) + 1)
    pts = []
    for osis, votes in best.items():
        book, ch = osis.split(".")[0], int(osis.split(".")[1])
        frac = (BOOKS.index(book) + min(ch, 50) / 52) / len(BOOKS)
        a = -math.pi / 2 + 2 * math.pi * frac
        r = rmax - (rmax - rmin) * math.log(votes + 1) / top
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a), "verse"))
    others = DATA["john316"]["candidates"]
    rnd = random.Random(316)
    for kind in ("person", "event", "place"):
        for _ in range(others.get(kind, 0)):
            a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(rmin * 0.9, rmin * 1.4)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), kind))
    for x, y, _ in pts:
        seg(g.shapes, cx, cy, x, y, "spoke", 0.5)
    for x, y, kind in pts:
        dot(g.shapes, x, y, 0.09, TYPE_COLOR[kind])
    dot(g.shapes, cx, cy, 0.3, "accent", name="John 3:16")
    return g, len(pts)


def draw_qr(shapes, data, x, y, size, dark="ink", light="white"):
    """A QR code drawn as squares (one rectangle per run of dark modules in a row)."""
    qr = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(data)
    qr.make(fit=True)
    m = qr.get_matrix()
    n = len(m)
    cell = size / n
    g = shapes.add_group_shape()
    g.name = "QR code: " + data
    box(g.shapes, x, y, size, size, light)
    for r, row in enumerate(m):
        c = 0
        while c < n:
            if row[c]:
                start = c
                while c < n and row[c]:
                    c += 1
                box(g.shapes, x + start * cell, y + r * cell, (c - start) * cell + 0.002,
                    cell + 0.002, dark)
            else:
                c += 1
    return g


# ---------------------------------------------------------------- the slides

def slide_1_title(prs):
    s = new_slide(prs, dark=True)
    sh = s.shapes
    text(sh, 0.8, 1.9, 6.6, 1.1, "VerseNet", size=66, bold=True, font="head",
         color="white", name="Title")
    text(sh, 0.8, 3.05, 6.4, 1.0, "Choosing the few connections that matter, beside the verse you read",
         size=22, color="dark_text", name="Subtitle")
    text(sh, 0.8, 4.35, 6.4, 0.35, "A visual Neo4j-based Bible knowledge network",
         size=14, color="muted", italic=True)
    text(sh, 0.8, 5.55, 6.6, 0.9,
         [[{"text": PRESENTER, "bold": True, "color": "white"}],
          f"CS 398 Senior Project · Calvin University · {DATE}",
          f"Advisor: {ADVISOR}"], size=14, color="dark_text", spacing=3,
         name="Presenter")
    draw_chosen(sh, 10.05, 3.75, 1.85, 0.42, labels=False, center_d=0.85, light=True)
    text(sh, 8.4, 6.3, 3.3, 0.3, f"John 3:16 in VerseNet: 9 of {TOTAL} connections",
         size=10, color="muted", align="center", name="Caption")


def slide_2_problem(prs):
    s = new_slide(prs)
    sh = s.shapes
    j = DATA["john316"]
    title(s, f"A verse has {j['totalCandidates']} connections. A reader needs a few")
    # left: everything
    g, count = draw_everything(sh, 3.35, 3.95, 0.75, 2.05)
    text(sh, 0.4, 6.15, 5.9, 0.6,
         [[{"text": "Everything", "bold": True}],
          f"{count} candidates for John 3:16: {j['candidates']['cross_ref']} cross-referenced "
          f"verses, {j['candidates']['person']} people, {j['candidates']['event']} event"],
         size=13, color="ink2", align="center", name="Caption left")
    arrow(sh, 5.75, 3.7, 0.55, 0.5, "line", name="Arrow")
    # right: the nine
    draw_chosen(sh, 9.7, 3.85, 1.45, 0.4)
    text(sh, 7.3, 6.15, 5.2, 0.6,
         [[{"text": "VerseNet", "bold": True, "color": "accent"}],
          "9 chosen by rules, each with its reason"],
         size=13, color="ink2", align="center", name="Caption right")
    text(sh, 0.6, 1.12, 12.1, 0.4,
         "Showing every connection shows nothing. VerseNet chooses, and says why.",
         size=16, color="ink2", name="Subtitle")
    page_number(s, 2)


def glyph_arcs(sh, x, y, w, h):
    rnd = random.Random(7)
    base = y + h
    for _ in range(26):
        a, b = sorted(rnd.uniform(x, x + w) for _ in range(2))
        r = (b - a) / 2
        if r < 0.05:
            continue
        mid = (a + b) / 2
        pts = [(mid - r * math.cos(t * math.pi / 16),
                base - min(r, h) * math.sin(t * math.pi / 16)) for t in range(17)]
        polyline(sh, pts, "verse", 0.5)


def glyph_list(sh, x, y, w, h):
    for i, f in enumerate((0.9, 0.75, 0.95, 0.6, 0.85, 0.7)):
        box(sh, x, y + i * h / 6 + 0.04, w * f, 0.07, "muted",
            shape=MSO_SHAPE.ROUNDED_RECTANGLE)


def glyph_books(sh, x, y, w, h):
    hs = (0.95, 0.8, 1.0, 0.7, 0.9, 0.85, 1.0, 0.75)
    bw = w / len(hs)
    for i, f in enumerate(hs):
        box(sh, x + i * bw, y + h * (1 - f), bw - 0.04, h * f,
            "ink2" if i % 2 else "muted")


def glyph_focus(sh, x, y, w, h):
    cx, cy, r = x + w / 2, y + h / 2, h / 2 - 0.09
    kinds = ("verse", "verse", "person", "event", "verse", "place")
    for i, k in enumerate(kinds):
        a = -math.pi / 2 + 2 * math.pi * i / len(kinds)
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        seg(sh, cx, cy, px, py, "spoke", 1)
        dot(sh, px, py, 0.17, k)
    dot(sh, cx, cy, 0.28, "accent")


def slide_3_gap(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "Pictures show everything. Lists explain nothing",
          "What a reader of one verse can use today")
    cards = [
        ("Arc pictures", "Harrison & Römhild (2007), viz.bible",
         "Shows every link at once; cannot be asked about one verse", glyph_arcs),
        ("Verse lists", "Bible Gateway, Blue Letter Bible, Bible Hub",
         "Says which verses are related, not why, and does not rank them", glyph_list),
        ("Study software", "Logos Bible Software",
         "Deep, with a library of commentaries; about $10–20 a month", glyph_books),
        ("VerseNet", "this project",
         "A chosen few beside the text, each with its reason. Free", glyph_focus),
    ]
    cw, gap, x0, y0, ch = 2.85, 0.3, 0.6, 1.85, 4.75
    for i, (name, who, verdict, glyph) in enumerate(cards):
        x = x0 + i * (cw + gap)
        mine = name == "VerseNet"
        box(sh, x, y0, cw, ch, "accent_tint" if mine else "panel",
            "accent" if mine else "line", MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Card {name}", radius=0.05)
        g = sh.add_group_shape()
        g.name = f"Picture {name}"
        glyph(g.shapes, x + 0.35, y0 + 0.35, cw - 0.7, 1.35)
        text(sh, x + 0.3, y0 + 2.0, cw - 0.6, 0.4, name, size=19, bold=True, font="head",
             color="accent" if mine else "ink")
        text(sh, x + 0.3, y0 + 2.45, cw - 0.6, 0.55, who, size=12, color="muted",
             italic=True)
        text(sh, x + 0.3, y0 + 3.1, cw - 0.6, 1.4, verdict, size=15,
             color="ink" if mine else "ink2", bold=mine)
    page_number(s, 3)


def slide_4_demo(prs):
    s = new_slide(prs, dark=True)
    sh = s.shapes
    text(sh, 0.6, 0.42, 8, 0.8, "Live demo", size=40, bold=True, font="head",
         color="white", name="Title")
    text(sh, 0.6, 1.2, 12, 0.4, SITE_SHORT, size=16, color="muted", name="Address")
    cw, gap, x0, y0, ch = 3.85, 0.3, 0.6, 2.0, 4.6
    heads = ["John 3:16", "Matthew 27:35", "Connect to…"]
    for i, head in enumerate(heads):
        x = x0 + i * (cw + gap)
        box(sh, x, y0, cw, ch, "dark_panel", shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Step {i + 1}", radius=0.04)
        n = dot(sh, x + 0.55, y0 + 0.55, 0.55, "accent", name=f"Step number {i + 1}")
        fill_text(n.text_frame, str(i + 1), size=20, bold=True, color="white",
                  align="center", font="head")
        n.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        text(sh, x + 1.0, y0 + 0.3, cw - 1.2, 0.55, head, size=18, bold=True,
             color="white", anchor="middle")
    # step 1: the two things to point at
    chosen = {n["id"]: n for n in DATA["john316"]["chosen"]}
    items = [chosen["Rom.5.8"], chosen["nicodemus_2204"], chosen["Jesus and Nicodemus"]]
    for k, n in enumerate(items):
        yy = y0 + 1.35 + k * 0.95
        dot(sh, x0 + 0.5, yy + 0.17, 0.26, TYPE_COLOR[n["type"]])
        text(sh, x0 + 0.8, yy, cw - 1.0, 0.8,
             [[{"text": node_label(n), "bold": True, "color": "white"}],
              short_reason(n)], size=14, color="dark_text")
    # step 2: Psalm 22:18 and the words it shares
    x = x0 + cw + gap
    m = DATA["matt2735"]
    ps = [r for r in m["refs"] if r["id"] == "Ps.22.18"][0]
    text(sh, x + 0.35, y0 + 1.25, cw - 0.6, 0.7,
         [[{"text": "→ " + pretty(ps["id"]), "bold": True, "color": "white"}],
          ps["reason"]], size=14, color="dark_text")
    text(sh, x + 0.35, y0 + 2.1, cw - 0.6, 0.3, "Words they share, marked on the page:",
         size=12, color="muted")
    cx, cy = x + 0.35, y0 + 2.5
    for word in ps["shared"]:
        ww = 0.22 + 0.105 * len(word)
        if cx + ww > x + cw - 0.3:
            cx, cy = x + 0.35, cy + 0.5
        c = box(sh, cx, cy, ww, 0.38, "event", shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                name=f"Word {word}", radius=0.3)
        fill_text(c.text_frame, word, size=13, bold=True, color="white", align="center")
        c.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        cx += ww + 0.12
    others = [pretty(r["id"]).split(" ")[0] for r in m["refs"]
              if r["id"].split(".")[0] in ("Mark", "Luke", "John")]
    text(sh, x + 0.35, y0 + 3.65, cw - 0.6, 0.7,
         "and the same moment in " + ", ".join(others[:-1]) + " and " + others[-1],
         size=13, color="dark_text")
    # step 3: the line of descent
    x = x0 + 2 * (cw + gap)
    p = DATA["ruthDavid"]
    for k, node in enumerate(p["nodes"]):
        yy = y0 + 1.35 + k * 0.78
        dot(sh, x + 0.55, yy + 0.2, 0.36, "person", name=node["label"])
        text(sh, x + 0.9, yy + 0.02, 1.6, 0.36, node["label"], size=15, bold=True,
             color="white", anchor="middle")
        if k < len(p["steps"]):
            seg(sh, x + 0.55, yy + 0.38, x + 0.55, yy + 0.78 + 0.02, "muted", 1.5)
            text(sh, x + 0.9, yy + 0.43, 2.0, 0.3, p["steps"][k]["text"].lower(),
                 size=11, color="muted", italic=True)
    page_number(s, 4, dark=True)


def slide_5_how(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "The database fetches candidates; Python chooses")
    bw, gap, x0, y0, bh = 3.0, 1.55, 0.6, 1.5, 2.15
    stages = [
        ("Neo4j", "fetches candidates", "verse_tint", "verse",
         [f"{NUMBERS['nodes']} nodes", f"{NUMBERS['relationships']} relationships",
          f"{NUMBERS['cross_refs']} cross-references"]),
        ("Python · focus.py", "chooses, by a rule for each kind", "accent_tint", "accent",
         ["plain functions", "thresholds as constants", "unit tests, no database needed"]),
        ("The reader", "shows about 9", "panel", "ink",
         ["each with its reason:", "“956 votes, cited both ways”", f"“Showing 9 of {TOTAL}”"]),
    ]
    for i, (head, verb, fill, col, lines) in enumerate(stages):
        x = x0 + i * (bw + gap)
        box(sh, x, y0, bw, bh, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Stage {head}", radius=0.06)
        text(sh, x + 0.25, y0 + 0.18, bw - 0.5, 0.4, head, size=18, bold=True,
             font="head", color=col)
        text(sh, x + 0.25, y0 + 0.6, bw - 0.5, 0.35, verb, size=13, italic=True,
             color="ink2")
        text(sh, x + 0.25, y0 + 1.05, bw - 0.5, 1.0, lines, size=13, color="ink")
    # one grey dot per candidate between Neo4j and Python, 9 coloured between Python and the reader
    g = sh.add_group_shape()
    g.name = f"{TOTAL} candidates"
    gx = x0 + bw + 0.12
    for k in range(DATA["john316"]["totalCandidates"]):
        r, c = divmod(k, 12)
        dot(g.shapes, gx + c * 0.11 + 0.05, y0 + 0.55 + r * 0.11, 0.075, "muted")
    text(sh, gx - 0.05, y0 + 1.45, 1.4, 0.5, [f"{TOTAL} candidates", "for John 3:16"],
         size=11, color="ink2", align="center")
    g = sh.add_group_shape()
    g.name = "9 chosen"
    gx = x0 + 2 * bw + gap + 0.45
    for k, n in enumerate(DATA["john316"]["chosen"]):
        r, c = divmod(k, 3)
        dot(g.shapes, gx + c * 0.24 + 0.1, y0 + 0.5 + r * 0.24, 0.17, TYPE_COLOR[n["type"]])
    text(sh, gx - 0.4, y0 + 1.45, 1.4, 0.5, ["9 chosen", "by type quota"],
         size=11, color="ink2", align="center")
    # one rule per kind of node
    rules = [
        ("verse", "Verse", "Cross-references by readers’ votes, ×1.5 when each cites the other, at most 2 from one book"),
        ("person", "Person", "Their events, family with the real relation word, the people named with them"),
        ("place", "Place", "People scored by together × share, so Moses and Israel do not crowd out Rahab at Jericho"),
        ("event", "Event", "Its people, the event before and after, its key verses and places"),
    ]
    text(sh, 0.6, 4.0, 12, 0.4, "Each kind of node has its own rule", size=18, bold=True,
         font="head")
    for i, (kind, name, rule) in enumerate(rules):
        r, c = divmod(i, 2)
        x, y = 0.6 + c * 6.2, 4.6 + r * 1.15
        dot(sh, x + 0.2, y + 0.2, 0.32, kind, name=f"Rule dot {name}")
        text(sh, x + 0.55, y, 5.4, 1.0,
             [[{"text": name, "bold": True, "color": kind}], rule], size=14, color="ink")
    page_number(s, 5)


def slide_6_results(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "All four success criteria met at the stretch level")
    cards = [
        ("1 · Database", NUMBERS["cross_refs"], 30,
         f"cross-references, each with its votes (goal: {NUMBERS['cross_refs_goal']})"),
        ("2 · Performance", NUMBERS["import_time"], 30,
         f"to import 340,000 rows (goal: under 1 min). A focus graph: "
         f"{NUMBERS['focus_local']} locally, {NUMBERS['focus_online']} online"),
        ("3 · Visualization", "Arc diagram", 24,
         "book and verse views, OT/NT filter, click to highlight, live API"),
        ("4 · Search", "“shepard” → Shepherd", 18,
         "every node type, typos, lines of scripture, references"),
    ]
    cw, chh, x0, y0, gap = 2.95, 2.4, 0.6, 1.55, 0.25
    for i, (label, big, bigsize, desc) in enumerate(cards):
        r, c = divmod(i, 2)
        x, y = x0 + c * (cw + gap), y0 + r * (chh + gap)
        box(sh, x, y, cw, chh, "panel", "line", MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Criterion {label}", radius=0.05)
        text(sh, x + 0.22, y + 0.2, 1.7, 0.3, label, size=12, bold=True, color="muted")
        b = box(sh, x + cw - 1.05, y + 0.18, 0.85, 0.3, "place",
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="Stretch badge", radius=0.5)
        fill_text(b.text_frame, "STRETCH", size=9, bold=True, color="white", align="center")
        b.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        text(sh, x + 0.22, y + 0.6, cw - 0.4, 0.6, big, size=bigsize, bold=True,
             font="head", color="verse", anchor="middle")
        text(sh, x + 0.22, y + 1.3, cw - 0.4, 1.0, desc, size=12, color="ink2")
    # right: every node shows something (native chart)
    total = NUMBERS["people"] + NUMBERS["places"] + NUMBERS["events"]
    text(sh, 7.15, 1.55, 5.6, 0.4, "Beyond the criteria: every node shows something",
         size=17, bold=True, font="head")
    text(sh, 7.15, 1.98, 5.6, 0.35,
         f"All {total:,} people, places and events opened: none shows an empty graph",
         size=13, color="ink2")
    cd = CategoryChartData()
    cats = list(NUMBERS["shows"])
    cd.categories = [f"{c} ({NUMBERS[c.lower()]:,})" for c in cats]
    for k, name in enumerate(("1–2 nodes", "3–6 nodes", "7 or more")):
        cd.add_series(name, [NUMBERS["shows"][c][k] for c in cats])
    gf = sh.add_chart(XL_CHART_TYPE.BAR_STACKED_100, E(7.0), E(2.45), E(5.8), E(4.3), cd)
    gf.name = "Chart: nodes shown per graph"
    ch = gf.chart
    ch.font.size = Pt(12)
    ch.font.name = FONT["body"]
    ch.font.color.rgb = rgb("ink2")
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.category_axis.reverse_order = True
    ch.category_axis.format.line.color.rgb = rgb("line")
    ch.category_axis.has_major_gridlines = False
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb("line")
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(10)
    va.tick_labels.number_format = '0%'
    va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.color.rgb = rgb("muted")
    plot = ch.plots[0]
    plot.gap_width = 60
    plot.overlap = 100
    for ser, fill, fc in zip(plot.series, ("D3DCE7", "8AA0BC", "3D5A80"),
                             ("ink", "white", "white")):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(fill)
        ser.data_labels.show_value = True
        ser.data_labels.number_format = '#,##0;;;'      # hide zeros
        ser.data_labels.number_format_is_linked = False
        ser.data_labels.position = XL_LABEL_POSITION.CENTER
        ser.data_labels.font.size = Pt(11)
        ser.data_labels.font.bold = True
        ser.data_labels.font.color.rgb = rgb(fc)
    page_number(s, 6)


def slide_7_norms(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "Design norms shaped the decisions")
    norms = [
        ("T", "Transparency", f"Picking 9 of {TOTAL} is a judgment made for the reader",
         "Every node says why it was chosen; the rules and their numbers are on the page",
         f"“Showing 9 of {TOTAL} connections”"),
        ("A", "Accuracy", "Data can state tradition as fact, and can be wrong",
         "Ranked by readers’ votes, not by me; writers labelled as tradition; 5 data faults found and repaired",
         "“traditionally attributed”"),
        ("S", "Stewardship", "A link out of context can make a verse say what it does not",
         "Every connection opens the whole chapter; the graph shows, it does not interpret",
         "“the whole chapter, never an excerpt”"),
        ("P", "Privacy", "What someone searches for in Scripture is personal",
         "No accounts and no cookies; only the last place read, in the reader’s browser",
         "“no accounts, no cookies”"),
    ]
    cw, gap, x0, y0, ch = 2.85, 0.3, 0.6, 1.5, 4.25
    for i, (letter, name, risk, so, quote) in enumerate(norms):
        x = x0 + i * (cw + gap)
        box(sh, x, y0, cw, ch, "panel", "line", MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Norm {name}", radius=0.05)
        c = dot(sh, x + 0.55, y0 + 0.6, 0.56, "accent", name=f"Icon {name}")
        fill_text(c.text_frame, letter, size=20, bold=True, color="white",
                  font="head", align="center")
        c.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        text(sh, x + 0.95, y0 + 0.35, cw - 1.05, 0.5, name, size=18, bold=True,
             font="head", anchor="middle")
        text(sh, x + 0.27, y0 + 1.15, cw - 0.5, 1.15,
             [[{"text": "RISK  ", "bold": True, "color": "muted", "size": 10}, risk]],
             size=13, color="ink2")
        text(sh, x + 0.27, y0 + 2.15, cw - 0.5, 1.3,
             [[{"text": "SO  ", "bold": True, "color": "accent", "size": 10}, so]],
             size=13, color="ink")
        q = box(sh, x + 0.22, y0 + ch - 0.85, cw - 0.44, 0.6, "white", "line",
                MSO_SHAPE.ROUNDED_RECTANGLE, name=f"Example {name}", radius=0.2)
        fill_text(q.text_frame, quote, size=12, italic=True, color="ink2", align="center")
        q.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        q.text_frame.word_wrap = True
    text(sh, 0.6, 6.0, 12, 0.3, "Norms from Shaping a Digital World (Schuurman, 2013)",
         size=11, color="muted", italic=True, name="Source")
    page_number(s, 7)


def slide_8_problems(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "What went wrong, and what is still open")
    text(sh, 0.6, 1.45, 6, 0.4, "Solved by measuring all the data", size=18, bold=True,
         font="head", color="place")
    probs = [
        ("Famous names crowded out the rest", "Moses ranked above Rahab at Jericho",
         "A rule for each kind of node: a place scores people by together × share"),
        ("Faults in the base data", "273 places never linked to their verses; every death place a copy of the birth place",
         "Ask one question of every node (check_all.py); 5 repair scripts with backups"),
        ("The site was down for 9 days", "The billing account closed and the free database paused",
         "Found the cause, restored it; a daily keep-alive request"),
    ]
    for i, (head, seen, fix) in enumerate(probs):
        y = 2.0 + i * 1.6
        n = dot(sh, 0.85, y + 0.22, 0.42, "place", name=f"Problem {i + 1}")
        fill_text(n.text_frame, str(i + 1), size=15, bold=True, color="white", align="center")
        n.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        text(sh, 1.3, y, 5.3, 1.5,
             [[{"text": head, "bold": True, "size": 15}],
              [{"text": seen, "color": "ink2"}],
              [{"text": "→ ", "bold": True, "color": "place"}, {"text": fix}]],
             size=13, spacing=2)
    # right: open
    px, py, pw, ph = 7.0, 1.45, 5.75, 5.4
    box(sh, px, py, pw, ph, "verse_tint", shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        name="Open question panel", radius=0.04)
    text(sh, px + 0.35, py + 0.25, pw - 0.7, 0.4, "Still open", size=18, bold=True,
         font="head", color="verse")
    text(sh, px + 0.35, py + 0.7, pw - 0.7, 0.55, "Is the picture better than the list?",
         size=22, italic=True, font="head")
    text(sh, px + 0.35, py + 1.35, pw - 0.7, 0.35,
         "Give each kind of node an axis, so a line’s length means something:",
         size=13, color="ink2")
    axes = [("verse", "Verse", "order of the Bible"), ("event", "Event", "time"),
            ("place", "Place", "map"), ("person", "Person", "generations")]
    for i, (kind, name, axis) in enumerate(axes):
        y = py + 1.95 + i * 0.5
        dot(sh, px + 0.55, y + 0.15, 0.24, kind)
        text(sh, px + 0.8, y, 1.0, 0.3, name, size=14, bold=True, color=kind)
        seg(sh, px + 1.85, y + 0.15, px + 3.0, y + 0.15, kind, 1.5)
        for t in range(4):
            seg(sh, px + 1.85 + t * 0.38, y + 0.08, px + 1.85 + t * 0.38, y + 0.22, kind, 1)
        text(sh, px + 3.15, y, 2.3, 0.3, axis, size=14)
    text(sh, px + 0.35, py + 4.1, pw - 0.7, 1.2,
         [[{"text": "Next: ", "bold": True}, "a test with 5–8 readers, list against picture"],
          [{"text": "Also: ", "bold": True},
           "the missing events (the passion, the resurrection); a Chinese translation beside the English"]],
         size=13, spacing=6)
    page_number(s, 8)


def slide_9_thanks(prs):
    s = new_slide(prs, dark=True)
    sh = s.shapes
    text(sh, 0.8, 1.4, 7, 1.1, "Thank you", size=58, bold=True, font="head",
         color="white", name="Title")
    text(sh, 0.8, 2.55, 7, 0.6, "Questions?", size=28, color="dark_text")
    text(sh, 0.8, 3.75, 7.2, 1.6,
         [[{"text": "Try it  ", "bold": True, "color": "white"}, SITE_SHORT],
          [{"text": "Code  ", "bold": True, "color": "white"}, REPO],
          [{"text": "Feedback  ", "bold": True, "color": "white"},
           "the “Send feedback” button on the site"]],
         size=15, color="dark_text", spacing=8, name="Links")
    text(sh, 0.8, 5.6, 7.2, 0.7,
         f"Thanks to {ADVISOR}, for the data and the direction",
         size=13, color="muted", italic=True, name="Thanks")
    draw_qr(sh, SITE, 9.15, 1.75, 3.1)
    text(sh, 9.15, 4.95, 3.1, 0.3, "Open VerseNet", size=12, color="muted",
         align="center")
    page_number(s, 9, dark=True)


# ---------------------------------------------------------------- what to say

NOTES = [
    # 1
    "0:00–0:10. Hi, I'm Martin. My project is VerseNet: a reader for the Bible that "
    "shows, beside the verse you read, the few connections that matter.",
    # 2
    f"0:10–1:00. Take John 3:16. On the site it has {TOTAL} connections: {CAND['cross_ref']} verses "
    f"that readers linked to it, {CAND['person']} people, {CAND['event']} event. On the left is all of them. Showing all of them "
    "shows nothing. On the right is what VerseNet shows: nine, chosen by rules, and each one "
    "says why it is there. That is the vision: choose, and say why.",
    # 3
    "1:00–1:30. What exists today: whole-Bible pictures like Harrison's famous arc poster "
    "show everything at once. Verse lists like Bible Gateway tell you which verses are "
    "related, not why. Logos is deep but costs ten to twenty dollars a month. Nothing I "
    "found chooses a few and explains each one, for free.",
    # 4
    "1:30–4:00. LIVE DEMO (switch to the browser).\n"
    "1) John 3:16 (about 60 s): Romans 5:8, 956 votes, and the two verses cite each other. "
    "Nicodemus: he is not named in this verse, but he is the one Jesus is talking to; the "
    "graph finds him through the event.\n"
    "2) Click Matthew 27:35 (about 50 s): Psalm 22:18. The shared words are marked: garments, "
    "lots, cast, vesture. That is the 'why'.\n"
    "3) Connect to, from Ruth to David (about 40 s): Ruth, mother of Obed, father of Jesse, "
    "father of David.\n"
    "If the network fails, play the backup video.",
    # 5
    "4:00–4:50. How it chooses. Neo4j holds 43,912 nodes and 343,555 cross-references. "
    "The database only fetches candidates; Python chooses. Every rule is a plain function "
    "with its numbers at the top and unit tests. And each kind of node has its own rule. "
    "For a place, a name found everywhere, like Moses, must not crowd out Rahab at Jericho.",
    # 6
    "4:50–5:40. All four success criteria reached the stretch level: 343,555 cross-references "
    "with votes, a 7-second import, the arc diagram, and a search across every node type that "
    "tolerates typos. Beyond the criteria: I opened every person, place and event, 4,686 of "
    "them, through the API. None shows an empty graph.",
    # 7
    f"5:40–6:20. The norms shaped decisions. Transparency: picking nine of {TOTAL} is a judgment, "
    f"so every node says why, and the page says 'showing 9 of {TOTAL}'. Accuracy: links are ranked "
    "by readers' votes, not by me, and writers are called 'traditionally attributed'. "
    "Stewardship: every link opens the whole chapter. Privacy: no accounts, no cookies.",
    # 8
    "6:20–7:10. What went wrong. Famous names won everywhere, so each kind of node got its "
    "own rule. The base data had faults, 273 places never linked to their verses, found by "
    "checking every node, not examples. And the site went down for nine days when billing "
    "closed. What is still open: is the picture better than the list? My next step would be "
    "an axis for each kind of node, and a test with real readers.",
    # 9
    "7:10–7:20. Thank you. The site and the code are open; scan the code to try it, and "
    "use Send feedback. Questions?",
]


def render_png(pptx_path, out_dir):
    """Export every slide as PNG through PowerPoint (Windows only, no extra packages:
    PowerShell drives PowerPoint)."""
    import subprocess
    out_dir.mkdir(exist_ok=True)
    ps = (
        "$app = New-Object -ComObject PowerPoint.Application; "
        f"$d = $app.Presentations.Open('{pptx_path.resolve()}', $true, $false, $false); "
        "$i = 1; foreach ($s in $d.Slides) { "
        f"$s.Export('{out_dir.resolve()}\\slide-' + $i + '.png', 'PNG', 1600, 900); $i++ }}; "
        "$d.Close()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    prs = Presentation()
    prs.slide_width, prs.slide_height = E(W), E(H)
    builders = [slide_1_title, slide_2_problem, slide_3_gap, slide_4_demo, slide_5_how,
                slide_6_results, slide_7_norms, slide_8_problems, slide_9_thanks]
    for build, note in zip(builders, NOTES):
        build(prs)
        prs.slides[-1].notes_slide.notes_text_frame.text = note
    prs.core_properties.title = "VerseNet: final presentation"
    prs.core_properties.author = PRESENTER
    prs.save(OUT)
    print(f"wrote {OUT} ({len(prs.slides)} slides)")
    if args.render:
        render_png(OUT, HERE / "render")
        print(f"rendered to {HERE / 'render'}")


if __name__ == "__main__":
    sys.exit(main())
