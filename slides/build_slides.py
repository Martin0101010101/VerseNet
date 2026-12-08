"""
Build the final presentation (CS 398, 2026-12-08, 8 minutes) as a PowerPoint file.
Seven slides, the seven parts the course asks for, written from slides/script.md.

Why this exists (2026-12-07):
    Every shape, word, chart and picture on every slide comes from this file, so the
    deck can be changed here and rebuilt. Nothing is a generated image: the graphs are
    drawn from slides/data.json (real answers of the API, see fetch_data.py) as
    ordinary PowerPoint circles and lines, and the QR code
    is drawn as small squares. In PowerPoint every element can still be clicked,
    moved and recoloured; each has a name in the Selection Pane (Home > Arrange >
    Selection Pane).

How to change the deck:
    - A number: NUMBERS below. Each is used on every slide that shows it.
    - Words on a slide: the function for that slide (slide_1_title ... slide_7_thanks).
    - Colours and fonts: COLOR and FONT below.
    - The speaker notes: they are read from slides/script.md, the talk itself.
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
import re
import sys

import qrcode
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Pt


HERE = pathlib.Path(__file__).parent
DATA = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
OUT = HERE / "VerseNet-final.pptx"

# ---------------------------------------------------------------- what the deck says

NUMBERS = {
    "nodes": "43,912",
    "relationships": "433,245",
    "cross_refs": "343,555",
    "import_time": "7 s",
    "people": 3060, "places": 1217, "events": 409,
}
SITE = "https://versenet-657723931017.us-central1.run.app"
SITE_SHORT = "versenet-657723931017.us-central1.run.app"
DEMO_URL = SITE + "/#John.3/verse/John.3.16"     # the demo starts here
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
    text(slide.shapes, W - 1.6, H - 0.42, 1.1, 0.25, f"{n} / 7", size=10,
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
    text(sh, 0.8, 2.0, 6.6, 1.1, "VerseNet", size=66, bold=True, font="head",
         color="white", name="Title")
    text(sh, 0.8, 3.15, 7.9, 1.0, "The Bible as a graph database, and a reader on top of it",
         size=22, color="dark_text", name="Subtitle")
    text(sh, 0.8, 5.55, 6.6, 0.9,
         [[{"text": PRESENTER, "bold": True, "color": "white"}],
          f"CS 398 Senior Project · Calvin University · {DATE}",
          f"Advisor: {ADVISOR}"], size=14, color="dark_text", spacing=3,
         name="Presenter")
    draw_chosen(sh, 10.05, 3.75, 1.85, 0.42, labels=False, center_d=0.85, light=True)
    text(sh, 8.4, 6.3, 3.3, 0.3, "John 3:16 in the reader", size=10, color="muted",
         align="center", name="Caption")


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


def glyph_focus(sh, x, y, w, h):
    cx, cy, r = x + w / 2, y + h / 2, h / 2 - 0.09
    kinds = ("verse", "verse", "person", "event", "verse", "place")
    for i, k in enumerate(kinds):
        a = -math.pi / 2 + 2 * math.pi * i / len(kinds)
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        seg(sh, cx, cy, px, py, "spoke", 1)
        dot(sh, px, py, 0.17, k)
    dot(sh, cx, cy, 0.28, "accent")


def glyph_chain(sh, x, y, w, h):
    """Connect to…: four people joined in a line."""
    n = 4
    cy = y + h / 2
    xs = [x + 0.2 + k * (w - 0.4) / (n - 1) for k in range(n)]
    for a, b in zip(xs, xs[1:]):
        seg(sh, a, cy, b, cy, "person", 1.5)
    for k, px in enumerate(xs):
        dot(sh, px, cy, 0.3 if k in (0, n - 1) else 0.22, "person", "white")


def slide_2_vision(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "The Bible as a graph", "The reader is one way to look at it")
    # bottom: the graph database
    bx, by, bw, bh = 0.6, 4.55, 12.13, 2.25
    box(sh, bx, by, bw, bh, "verse_tint", shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        name="Graph database", radius=0.06)
    text(sh, bx + 0.35, by + 0.3, 3.6, 0.45, "Graph database", size=20, bold=True,
         font="head", color="verse")
    text(sh, bx + 0.35, by + 0.8, 3.6, 0.7,
         [f"{NUMBERS['nodes']} nodes", f"{NUMBERS['relationships']} relationships"],
         size=14, color="ink2")
    for i, kind in enumerate(("verse", "person", "place", "event")):
        lx = bx + 0.35 + (i % 2) * 1.55
        ly = by + 1.55 + (i // 2) * 0.3
        dot(sh, lx + 0.08, ly + 0.12, 0.14, kind)
        text(sh, lx + 0.25, ly, 1.2, 0.25, kind.capitalize(), size=11, color="ink2")
    g = sh.add_group_shape()
    g.name = "Nodes and relationships"
    rnd = random.Random(44)
    kinds = ["verse"] * 6 + ["person"] * 2 + ["place", "event"]
    pts = [(rnd.uniform(bx + 4.3, bx + bw - 0.3), rnd.uniform(by + 0.25, by + bh - 0.25),
            rnd.choice(kinds)) for _ in range(110)]
    for i, (x1, y1, _) in enumerate(pts):
        for x2, y2, _ in pts[i + 1:]:
            if math.hypot(x1 - x2, y1 - y2) < 0.62:
                seg(g.shapes, x1, y1, x2, y2, "spoke", 0.6)
    for x, y, kind in pts:
        dot(g.shapes, x, y, 0.12, kind)
    # top: windows onto it
    windows = [("The reader", "about nine, each with its reason", glyph_focus, True),
               ("Arc diagram", "every cross-reference between books", glyph_arcs, False),
               ("Connect to…", "how two nodes are joined", glyph_chain, False)]
    ww, gap, wy, wh = 3.55, 0.75, 1.7, 2.35
    x0 = (W - 3 * ww - 2 * gap) / 2
    for i, (head, sub, glyph, mine) in enumerate(windows):
        x = x0 + i * (ww + gap)
        seg(sh, x + ww / 2, wy + wh, x + ww / 2, by, "accent" if mine else "spoke",
            2 if mine else 1.25)
        box(sh, x, wy, ww, wh, "accent_tint" if mine else "panel",
            "accent" if mine else "line", MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Window {head}", radius=0.06)
        pic = sh.add_group_shape()
        pic.name = f"Picture {head}"
        glyph(pic.shapes, x + 0.9, wy + 0.25, ww - 1.8, 1.05)
        text(sh, x + 0.2, wy + 1.42, ww - 0.4, 0.4, head, size=18, bold=True, font="head",
             color="accent" if mine else "ink", align="center")
        text(sh, x + 0.2, wy + 1.85, ww - 0.4, 0.35, sub, size=12, color="ink2",
             align="center")
    page_number(s, 2)


def loop(shapes, cx, cy, r, start, end, color, width=1.5, name=None):
    """An arc (a self-link) of radius r around (cx, cy), from angle start to end (degrees)."""
    pts = [(cx + r * math.cos(math.radians(start + (end - start) * t / 24)),
            cy + r * math.sin(math.radians(start + (end - start) * t / 24))) for t in range(25)]
    return polyline(shapes, pts, color, width, name)


def slide_3_demo(prs):
    s = new_slide(prs, dark=True)
    sh = s.shapes
    text(sh, 0.8, 1.25, 6.2, 1.0, "Live demo", size=54, bold=True, font="head",
         color="white", name="Title")
    text(sh, 0.8, 2.45, 6.0, 1.3,
         "Every verse is linked to the people and places it names and the event it "
         "describes; people to their family and their events; verses to each other. "
         "The reader walks these links from whatever you select.",
         size=16, color="dark_text", name="What is inside")
    b = box(sh, 0.8, 4.25, 6.0, 0.95, "accent", shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            name="Link to John 3:16", radius=0.2)
    b.click_action.hyperlink.address = DEMO_URL
    tf = b.text_frame
    tf.margin_left = E(0.35)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    # The link is on the shapes, not on the words: a linked word takes the theme's blue.
    fill_text(tf, "Open John 3:16 in VerseNet  →", size=22, bold=True, color="white")
    a = text(sh, 0.8, 5.35, 6.2, 0.3, DEMO_URL, size=11, color="muted", name="Address")
    a.click_action.hyperlink.address = DEMO_URL
    # right: what the graph holds, and how it is joined (counts from the database)
    g = sh.add_group_shape()
    g.name = "What the graph holds"
    nodes = {"verse": (10.15, 3.75, 1.25), "event": (10.15, 1.45, 0.95),
             "person": (8.35, 5.75, 0.95), "place": (11.95, 5.75, 0.95)}
    edges = [("verse", "event", "describes", "14,615", 0.85, -0.05),     # label offsets: off the lines
             ("verse", "person", "names", "28,283", 0.45, 0.3),
             ("verse", "place", "names", "7,286", 0.62, -0.25),
             ("person", "place", "born, died in", "122", 0.0, 0.22),
             ("person", "event", "took part in", "814", -0.95, 0.0)]
    for a_, b_, verb, n, dx, dy in edges:
        (x1, y1, _), (x2, y2, _) = nodes[a_], nodes[b_]
        seg(g.shapes, x1, y1, x2, y2, "muted", 1.5, name=f"{a_} {verb} {b_}")
        mx, my = (x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy
        text(g.shapes, mx - 0.8, my - 0.22, 1.6, 0.45,
             [[{"text": verb, "color": "dark_text"}], [{"text": n, "color": "muted", "size": 10}]],
             size=11, align="center", anchor="middle", name=f"Label {verb}")
    vx, vy, vd = nodes["verse"]
    loop(g.shapes, vx + vd / 2 + 0.05, vy, 0.42, -150, 150, "verse", 1.75, "cross-references")
    text(g.shapes, vx + vd / 2 + 0.55, vy - 0.25, 1.6, 0.5,
         [[{"text": "cross-references", "color": "dark_text"}],
          [{"text": NUMBERS["cross_refs"], "color": "muted", "size": 10}]], size=11,
         anchor="middle", name="Label cross-references")
    px, py, pd = nodes["person"]
    loop(g.shapes, px - pd / 2 - 0.05, py, 0.36, 30, 330, "person", 1.75, "family")
    text(g.shapes, px - pd / 2 - 1.55, py + 0.38, 1.4, 0.45,
         [[{"text": "family", "color": "dark_text"}],
          [{"text": "1,993", "color": "muted", "size": 10}]], size=11, align="right",
         anchor="middle", name="Label family")
    for kind, (x, y, d) in nodes.items():
        c = dot(g.shapes, x, y, d, kind, "dark", name=kind.capitalize())
        fill_text(c.text_frame, kind.capitalize(), size=15 if kind == "verse" else 13,
                  bold=True, color="white", align="center")
        c.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.text_frame.word_wrap = False
    page_number(s, 3, dark=True)


def slide_4_accomplished(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "What I built, and how it is checked")
    layers = [   # top to bottom
        ("Online, free", "Cloud Run and AuraDB, free tiers", "panel", "ink"),
        ("Reader · Search · Arc diagram · Connect to", "one page, no build step", "panel", "ink"),
        ("API and rules", "FastAPI; the rules in plain Python", "panel", "ink"),
        ("Graph database", f"Neo4j, {NUMBERS['nodes']} nodes", "verse_tint", "verse"),
        ("Import", f"open data → graph in {NUMBERS['import_time']}", "panel", "ink"),
    ]
    lx, ly, lw, lh, lg = 0.6, 1.55, 5.4, 0.78, 0.13
    for i, (head, sub, fill, col) in enumerate(layers):
        y = ly + i * (lh + lg)
        box(sh, lx, y, lw, lh, fill, "line", MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Layer {head}", radius=0.12)
        text(sh, lx + 0.25, y + 0.1, lw - 0.5, 0.33, head, size=15, bold=True, color=col)
        text(sh, lx + 0.25, y + 0.42, lw - 0.5, 0.28, sub, size=12, color="ink2")
    text(sh, lx, ly + 5 * (lh + lg) + 0.05, lw, 0.3,
         "All four success criteria met at the stretch level", size=12, italic=True,
         color="muted", name="Criteria")
    cards = [
        ("Two kinds of tests", "164 + 1",
         "164 unit tests of the rules, no database, under a second; "
         "and check_all.py, which uses the site as a reader would"),
        ("It opens everything", f"{NUMBERS['people'] + NUMBERS['places'] + NUMBERS['events']:,}",
         "people, places and events, from every link in all 1,189 chapters. It fails if a "
         "graph is empty, a node has no reason, or a node shows twice. None does"),
    ]
    cx, cw, ch, cg = 6.55, 6.18, 2.2, 0.3
    for i, (head, big, line) in enumerate(cards):
        y = ly + i * (ch + cg)
        box(sh, cx, y, cw, ch, "panel", "line", MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Card {head}", radius=0.08)
        n = dot(sh, cx + 0.45, y + 0.45, 0.46, "accent", name=f"Number {i + 1}")
        fill_text(n.text_frame, str(i + 1), size=16, bold=True, color="white",
                  align="center", font="head")
        n.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        text(sh, cx + 0.85, y + 0.18, 2.6, 0.55, head, size=15, bold=True, anchor="middle")
        text(sh, cx + 2.9, y + 0.18, cw - 3.1, 0.55, big, size=20 if len(big) < 12 else 17,
             bold=True, font="head",
             color="verse", align="right", anchor="middle")
        text(sh, cx + 0.85, y + 0.9, cw - 1.1, 1.1, line, size=15, color="ink2")
    page_number(s, 4)


def slide_5_norms(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "How the design norms shaped it")
    norms = [
        ("T", "Transparency",
         "Every node says why it was chosen; every graph says how many it chose from",
         "A hidden filter: the few shown look like the meaning of the verse"),
        ("T", "Trust",
         "Cross-references from OpenBible.info, voted on by readers; pairs voted wrong left out, the rest ranked by votes",
         "Which verses are linked would be my opinion"),
        ("S", "Stewardship",
         "Free to use, on free services; a few chosen links, not a wall of them",
         "Cost keeps out students and pastors; a wall of links wastes their time"),
    ]
    cw, gap, x0, y0, ch = 3.85, 0.29, 0.6, 1.5, 4.5
    for i, (letter, name, did, without) in enumerate(norms):
        x = x0 + i * (cw + gap)
        box(sh, x, y0, cw, ch, "panel", "line", MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Norm {name}", radius=0.05)
        c = dot(sh, x + 0.6, y0 + 0.6, 0.6, "accent", name=f"Icon {name}")
        fill_text(c.text_frame, letter, size=22, bold=True, color="white",
                  font="head", align="center")
        c.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        text(sh, x + 1.05, y0 + 0.35, cw - 1.2, 0.5, name, size=21, bold=True,
             font="head", anchor="middle")
        text(sh, x + 0.3, y0 + 1.2, cw - 0.6, 0.3, "WHAT I DID", size=10, bold=True,
             color="muted")
        text(sh, x + 0.3, y0 + 1.5, cw - 0.6, 1.5, did, size=15, color="ink")
        seg(sh, x + 0.3, y0 + 3.05, x + cw - 0.3, y0 + 3.05, "line", 1)
        text(sh, x + 0.3, y0 + 3.2, cw - 0.6, 0.3, "WITHOUT IT", size=10, bold=True,
             color="accent")
        text(sh, x + 0.3, y0 + 3.5, cw - 0.6, 0.95, without, size=14, italic=True,
             color="ink2")
    text(sh, 0.6, 6.3, 12, 0.3,
         "Norms from Schuurman and VanderLeest, in Creation Regained (Dordt Press, 2026); "
         "Shaping a Digital World, ch. 4", size=11, color="muted", italic=True, name="Source")
    page_number(s, 5)


def slide_6_problems(prs):
    s = new_slide(prs)
    sh = s.shapes
    title(s, "Problems, and how I overcame them")
    pw, gap, x0, y0, ph = 5.9, 0.33, 0.6, 1.5, 5.0
    heads = [("Famous names win everywhere",
              "God is named in 8,587 verses, Jesus in over 1,800. At Jericho, Moses came above Rahab."),
             ("Faults in the base data",
              "Every death place a copy of the birth place; 273 places with no verses.")]
    for i, (head, seen) in enumerate(heads):
        x = x0 + i * (pw + gap)
        box(sh, x, y0, pw, ph, "panel", "line", MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"Problem {i + 1}", radius=0.04)
        n = dot(sh, x + 0.5, y0 + 0.5, 0.46, "accent", name=f"Number {i + 1}")
        fill_text(n.text_frame, str(i + 1), size=16, bold=True, color="white",
                  align="center", font="head")
        n.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        text(sh, x + 0.9, y0 + 0.25, pw - 1.1, 0.5, head, size=19, bold=True, font="head",
             anchor="middle")
        text(sh, x + 0.3, y0 + 0.95, pw - 0.6, 0.75, seen, size=14, color="ink2")
        text(sh, x + 0.3, y0 + 1.8, pw - 0.6, 0.35, "→  " + ("A rule for each kind of node"
             if i == 0 else "Ask one question of every node"), size=16, bold=True,
             color="accent")
    # 1: the nine slots of a verse, and the place score
    x = x0
    text(sh, x + 0.3, y0 + 2.4, pw - 0.6, 0.3, "A verse fills nine slots by quota",
         size=12, color="muted")
    slots = [("verse", 4, "cross-references"), ("event", 2, "events"),
             ("person", 2, "people"), ("place", 1, "place")]
    sx, sy, sz, sg = x + 0.3, y0 + 2.8, 0.5, 0.08
    k = 0
    for kind, count, label in slots:
        start = sx + k * (sz + sg)
        for _ in range(count):
            box(sh, sx + k * (sz + sg), sy, sz, sz, kind, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                name=f"Slot {label}", radius=0.15)
            k += 1
        end = sx + k * (sz + sg) - sg
        text(sh, start - 0.15, sy + sz + 0.06, end - start + 0.3, 0.45,
             [str(count), label], size=10, color=kind, align="center", bold=True)
    text(sh, x + 0.3, y0 + 3.95, pw - 0.6, 0.9,
         [[{"text": "At a place: ", "bold": True},
           "a person scores by how much of their own story happens there. Rahab comes first."]],
         size=13, color="ink")
    # 2: the loop that found and fixed the faults
    x = x0 + pw + gap
    steps = ["A check asks every node", "A repair script: preview, backup, safe to run twice",
             "The full check runs again"]
    for k, step in enumerate(steps):
        y = y0 + 2.4 + k * 0.72
        b = box(sh, x + 0.3, y, pw - 0.6, 0.55, "white", "line",
                MSO_SHAPE.ROUNDED_RECTANGLE, name=f"Step {k + 1}", radius=0.2)
        b.text_frame.margin_left = E(0.2)
        fill_text(b.text_frame, step, size=13.5, color="ink")
        b.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    text(sh, x + 0.3, y0 + 4.6 - 0.05, pw - 0.6, 0.35,
         "AI helped write the checks; the answers are counted, not guessed",
         size=12, italic=True, color="muted")
    page_number(s, 6)


def slide_7_thanks(prs):
    s = new_slide(prs, dark=True)
    sh = s.shapes
    text(sh, 0.8, 0.9, 7.5, 0.3, "FUTURE WORK", size=12, bold=True, color="muted")
    text(sh, 0.8, 1.25, 7.8, 0.6, "Is the picture better than the list?", size=28,
         italic=True, font="head", color="white", name="Question")
    text(sh, 0.8, 1.95, 7.8, 0.4,
         "Give each kind of node an axis, and test it with real readers", size=16,
         color="dark_text")
    seg(sh, 0.8, 2.85, 7.6, 2.85, "dark_panel", 1.25)
    text(sh, 0.8, 3.3, 7, 1.1, "Thank you", size=58, bold=True, font="head",
         color="white", name="Title")
    text(sh, 0.8, 4.45, 7, 0.6, "Questions?", size=28, color="dark_text")
    text(sh, 0.8, 5.65, 7.4, 0.7,
         [f"Thanks to {ADVISOR}", SITE_SHORT], size=13, color="muted", spacing=4,
         name="Thanks")
    draw_qr(sh, SITE, 9.15, 1.75, 3.1)
    text(sh, 9.15, 4.95, 3.1, 0.3, "Scan to try it", size=12, color="muted",
         align="center")
    page_number(s, 7, dark=True)


# ---------------------------------------------------------------- what to say

def notes_from_script():
    """The speaker notes are the talk itself, read from script.md (one source):
    for each of its seven parts, the spoken lines and the demo's steps."""
    parts, paras = [], None          # each part: its heading, then paragraphs (lists of lines)
    for line in (HERE / "script.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"## (\d) · (.+)", line)
        if m:
            paras = [[m.group(2)]]
            parts.append(paras)
        elif line.startswith("## "):
            paras = None
        elif paras is None:
            continue
        elif line.startswith("**Step"):
            paras.append([line.replace("**", "")])
        elif line.startswith("> "):
            if len(paras) == 1:          # the first spoken line: a paragraph of its own
                paras.append([])
            paras[-1].append(line[2:])
        elif line.strip() == ">":
            paras.append([])
    return ["\n\n".join(" ".join(p) for p in paras if p) for paras in parts]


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
    builders = [slide_1_title, slide_2_vision, slide_3_demo, slide_4_accomplished,
                slide_5_norms, slide_6_problems, slide_7_thanks]
    notes = notes_from_script()
    assert len(notes) == len(builders), f"script.md has {len(notes)} parts"
    for build, note in zip(builders, notes):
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
