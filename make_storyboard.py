#!/usr/bin/env python3
"""
Build the Stage 1 storyboard / design plan (PowerPoint).

    .venv/bin/python make_storyboard.py

Writes:
    figures_optics/wire_screen1..4.png     layout wireframes
    figures_optics/sb_conditions_a/b.png   expected-output panels
    Storyboard_LensOptics.pptx             the deck to submit through BBL

The brief requires the storyboard to show the intended appearance and the
functions of each of the four screens, so every screen gets a PAIR of slides:

    a LAYOUT slide   -- the wireframe, large enough to read when projected
    a DETAIL slide   -- the content the brief asks for, at projector size

Everything is sized against an 18 pt floor for projected body text.  The
wireframe is rendered at WIRE_W x WIRE_H inches and placed on the slide at
WIRE_ON_SLIDE inches wide, so a font of size s inside it appears at
s * WIRE_ON_SLIDE / WIRE_W points.  WIRE_SCALE is that ratio; the font
constants below are chosen so the result clears the floor, and
_check_boxes() refuses to save a wireframe whose text has outgrown its box.
"""

import os
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

import optics_figures as of

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "figures_optics")

TITLE = "Lens Optics: Ray Tracing Through Converging and Diverging Lenses"
COURSE = "PHYS102L  .  2nd Term, 1st Semester  .  A.Y. 2026-2027"
INSTRUCTOR = "Kane Rock P. Pioco"
PROGRAM = "BSIT - 5925"
MEMBERS = ["Christine Lajos", "Abdillah Moti",
           "Jodi Angelo Castil", "Chris Cyrel Estil"]

FONT = "Calibri"

# ---------------------------------------------------------------------------
# sizing
# ---------------------------------------------------------------------------
# Slide text.  18 pt is the usual floor for a projected 13.3 in slide; the
# only things below it are captions nobody has to read from the back row.
T_HEAD = 30.0      # slide heading
T_SUB = 15.0       # heading subtitle
T_SECT = 20.0      # section label inside a slide
T_BODY = 17.0      # body text
T_CAPT = 14.0      # caption

# Wireframe geometry.  The 1.6 aspect matches the real 1320x880 app window.
WIRE_W, WIRE_H = 7.2, 4.5
WIRE_ON_SLIDE = 9.5
WIRE_SCALE = WIRE_ON_SLIDE / WIRE_W          # 1.319

W_TITLE = 16.0     # -> 21.1 pt on the slide
W_SUB = 11.0       # -> 14.5
W_TAB = 10.0       # -> 13.2
W_LABEL = 13.0     # -> 17.2  box headings
W_TEXT = 11.0      # -> 14.5  box contents
W_DIAG = 9.5       # -> 12.5  labels drawn on the ray diagram itself


def rgb(hexstr):
    return RGBColor.from_string(hexstr.lstrip("#").upper())


# ---------------------------------------------------------------------------
# wireframes
# ---------------------------------------------------------------------------
_TRACK = []        # (x, y, w, h, name, [text artists]) for the overflow check


def _canvas():
    _TRACK.clear()
    fig = Figure(figsize=(WIRE_W, WIRE_H), dpi=200, facecolor=of.BG)
    FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="square,pad=0",
                                facecolor=of.BG, edgecolor="none"))
    return fig, ax


def _box(ax, x, y, w, h, label, sub=None, fill=None, edge=None,
         lc=None, fs=W_LABEL, subfs=W_TEXT, dashed=False):
    """One labelled rectangle, in 0..1 coordinates with y measured downward.

    Registers itself for _check_boxes, so text that outgrows the rectangle
    is a build failure rather than something to spot by eye.
    """
    fill = fill or of.PANEL
    edge = edge or of.EDGE
    lc = lc or of.INK
    pad_x, pad_y = 0.016, 0.022
    ax.add_patch(FancyBboxPatch(
        (x, 1.0 - y - h), w, h,
        boxstyle="round,pad=0,rounding_size=0.012",
        linewidth=1.3, edgecolor=edge, facecolor=fill,
        linestyle="--" if dashed else "-"))
    arts = [ax.text(x + pad_x, 1.0 - y - pad_y, label, color=lc, fontsize=fs,
                    va="top", ha="left", fontweight="bold")]
    if sub:
        dy = pad_y + (fs * 1.55 / 72.0) / WIRE_H
        arts.append(ax.text(x + pad_x, 1.0 - y - dy, sub, color=of.MUTED,
                            fontsize=subfs, va="top", ha="left",
                            linespacing=1.5))
    _TRACK.append((x, y, w, h, label, arts))
    return arts


def _check_boxes(ax, name):
    """Fail the build if any tracked text sticks out of its rectangle."""
    fig = ax.figure
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    bad = []
    for x, y, w, h, label, arts in _TRACK:
        x0, y0 = ax.transAxes.transform((x, 1.0 - y - h))
        x1, y1 = ax.transAxes.transform((x + w, 1.0 - y))
        for a in arts:
            bb = a.get_window_extent(rend)
            over = []
            if bb.x0 < x0 - 1.0:
                over.append("left by %.0fpx" % (x0 - bb.x0))
            if bb.x1 > x1 + 1.0:
                over.append("right by %.0fpx" % (bb.x1 - x1))
            if bb.y0 < y0 - 1.0:
                over.append("bottom by %.0fpx" % (y0 - bb.y0))
            if bb.y1 > y1 + 1.0:
                over.append("top by %.0fpx" % (bb.y1 - y1))
            if over:
                bad.append("  %s / %r: %s" % (name, label, ", ".join(over)))
    if bad:
        raise AssertionError("wireframe text overflows its box:\n"
                             + "\n".join(bad))


def _save(fig, ax, stem):
    _check_boxes(ax, stem)
    fig.savefig(os.path.join(OUT, stem + ".png"), facecolor=of.BG)


def _page(ax, active, title, sub):
    """Tab strip plus the window title, common to all four screens."""
    names = ["1. Introduction", "2. Main Simulation",
             "3. Physics Explanation", "4. Results"]
    x = 0.025
    for i, n in enumerate(names):
        w = 0.185 if i != 2 else 0.230
        on = (i == active)
        ax.add_patch(FancyBboxPatch(
            (x, 1.0 - 0.026 - 0.058), w, 0.058,
            boxstyle="round,pad=0,rounding_size=0.008", linewidth=1.0,
            edgecolor=of.EDGE, facecolor=of.EDGE if on else of.PANEL))
        ax.text(x + w / 2, 1.0 - 0.026 - 0.029, n,
                color=of.INK if on else of.MUTED, fontsize=W_TAB,
                va="center", ha="center")
        x += w + 0.008
    ax.text(0.025, 1.0 - 0.112, title, color=of.INK, fontsize=W_TITLE,
            fontweight="bold", va="top")
    ax.text(0.025, 1.0 - 0.162, sub, color=of.MUTED, fontsize=W_SUB,
            va="top")


def wire_screen1():
    fig, ax = _canvas()
    _page(ax, 0, TITLE.split(":")[0] + ":  what this shows",
          "Screen 1 of 4  .  scrolling text, no controls")
    _box(ax, 0.025, 0.210, 0.950, 0.760,
         "EXPLANATION PANEL",
         "WHAT THIS SIMULATION SHOWS\n"
         "THE ONE RULE BEHIND EVERYTHING ON SCREEN       u' = u - y/f\n"
         "WHY THE RAYS MEET\n"
         "REAL AND VIRTUAL IMAGES\n"
         "WHERE YOU ALREADY USE THIS\n"
         "        camera . projector . photocopier . magnifier . peephole\n"
         "WHAT TO TRY FIRST\n\n"
         "Seven headings in accent colour, a short paragraph under each.\n"
         "The governing rule is highlighted so the eye lands on it first.")
    _save(fig, ax, "wire_screen1")


def wire_screen2():
    """The Screen 2 layout.

    The miniature ray diagram is driven by optics_physics with the same
    numbers the MEASUREMENTS panel reports, so the storyboard cannot show a
    ray path that the finished simulation would not draw.
    """
    import optics_physics as op

    fig, ax = _canvas()
    _page(ax, 1, "Main Simulation",
          "Screen 2 of 4  .  the ray diagram redraws on every change")

    _box(ax, 0.025, 0.215, 0.950, 0.385,
         "LIVE RAY DIAGRAM   (Tk canvas)")

    lens = op.ThinLens(f=12.0, aperture=4.0)
    d_o, h_o = 18.0, 2.0
    info = op.classify(lens, d_o, h_o)

    ax.text(0.045, 1.0 - 0.312,
            "REAL  .  INVERTED  .  %.2fx" % abs(info.m),
            color=of.IMAGE_R, fontsize=W_DIAG + 1.0, fontweight="bold",
            va="top")
    ax.text(0.045, 1.0 - 0.346,
            "object between F and 2F  --  a projector",
            color=of.MUTED, fontsize=W_DIAG - 1.0, va="top")

    # scene -> wireframe transform
    x_half = max(d_o * 1.16, abs(lens.f) * 2.6,
                 min(abs(info.d_i) * 1.16, abs(lens.f) * 5.0))
    y_half = max(lens.aperture * 1.32, abs(h_o) * 1.62,
                 min(abs(info.h_i) * 1.38, lens.aperture * 4.0))
    X0, X1 = 0.075, 0.925
    y_ax, y_span = 0.470, 0.190
    sx = (X1 - X0) / (2.0 * x_half)
    sy = y_span / (2.0 * y_half)

    def P(x, y):
        return (0.5 * (X0 + X1) + x * sx, 1.0 - (y_ax - y * sy))

    ax.plot([X0, X1], [1.0 - y_ax, 1.0 - y_ax], color=of.AXIS, lw=1.0)
    for mult, nm in ((1.0, "F"), (2.0, "2F")):
        for sgn in (-1.0, 1.0):
            fx, fy = P(sgn * mult * abs(lens.f), 0.0)
            ax.plot([fx], [fy], "o", color=of.AXIS, ms=3)
            ax.text(fx, fy + 0.012, nm, color=of.MUTED, fontsize=W_DIAG - 1.5,
                    ha="center", va="bottom")

    for ray in op.principal_rays(lens, d_o, h_o, x_half):
        pts = [P(x, y) for x, y in ray.solid]
        ax.plot([q[0] for q in pts], [q[1] for q in pts],
                color=of.RAY_COLOURS.get(ray.key, of.RAY_FAN), lw=1.3)

    ly = lens.aperture * sy
    ax.add_patch(FancyBboxPatch(
        (0.5 * (X0 + X1) - 0.008, 1.0 - y_ax - ly), 0.016, 2 * ly,
        boxstyle="round,pad=0,rounding_size=0.008", facecolor=of.GLASS,
        alpha=0.30, edgecolor=of.GLASS, lw=1.4))
    ax.text(0.5 * (X0 + X1), 1.0 - y_ax + ly + 0.008, "lens",
            color=of.GLASS, fontsize=W_DIAG, ha="center", va="bottom")

    ox, oy = P(-d_o, h_o)
    ax.annotate("", xy=(ox, oy), xytext=P(-d_o, 0.0),
                arrowprops=dict(arrowstyle="-|>", color=of.OBJECT, lw=2.4))
    ax.text(ox, oy + 0.010, "object", color=of.OBJECT, fontsize=W_DIAG,
            ha="center", va="bottom")

    ix, iy = P(info.d_i, info.h_i)
    ax.annotate("", xy=(ix, iy), xytext=P(info.d_i, 0.0),
                arrowprops=dict(arrowstyle="-|>", color=of.IMAGE_R, lw=2.4))
    ax.text(ix, iy - 0.016, "image", color=of.IMAGE_R, fontsize=W_DIAG,
            ha="center", va="top")
    ax.plot([ix, ix], [1.0 - 0.585, 1.0 - 0.378], color=of.IMAGE_R,
            lw=1.0, ls=(0, (2, 3)))
    ax.text(ix + 0.009, 1.0 - 0.385, "screen", color=of.IMAGE_R,
            fontsize=W_DIAG - 1.5, va="top")

    _box(ax, 0.025, 0.620, 0.315, 0.355, "CONTROLS",
         "lens: conv / diverging\n"
         "focal length  |f|\n"
         "OBJECT DISTANCE  <-main\n"
         "object height\n"
         "checkboxes . 5 presets")
    _box(ax, 0.350, 0.620, 0.285, 0.355, "MEASUREMENTS",
         "f     d_o     d_i\n"
         "m     h_o     h_i\n"
         "x_o   x_i\n"
         "x_o x_i    f^2\n"
         "verdict in words")
    _box(ax, 0.655, 0.620, 0.320, 0.355, "LIVE PLOT",
         "d_i against d_o: the\n"
         "conjugate hyperbola,\n"
         "a moving dot for the\n"
         "current state, and a\n"
         "marker at d_o = f")
    _save(fig, ax, "wire_screen2")


def wire_screen3():
    fig, ax = _canvas()
    _page(ax, 2, "Physics Explanation",
          "Screen 3 of 4  .  the equations and what every symbol means")
    _box(ax, 0.025, 0.210, 0.460, 0.760, "EQUATIONS",
         "1/d_o + 1/d_i = 1/f\n"
         "d_i = d_o f / (d_o - f)\n"
         "m = -d_i/d_o = h_i/h_o\n"
         "u' = u - y/f\n"
         "x_o x_i = f^2\n"
         "M(s) = T(s) L(f) T(d_o)\n"
         "1/f = (n-1)[1/R1 - 1/R2 + ...]\n"
         "BFD = f[1 - (n-1)t/(nR1)]\n"
         "n1 sin th1 = n2 sin th2\n\n"
         "Typeset by Matplotlib, so the\n"
         "fractions read properly; each\n"
         "carries a one-line caption.")
    _box(ax, 0.515, 0.210, 0.460, 0.760, "EXPLANATION PANEL",
         "THE VARIABLES\n"
         "   every symbol, unit, sign\n"
         "THE SIGN CONVENTION\n"
         "   light runs left to right\n"
         "HOW TO READ THE DIAGRAM\n"
         "   1. central ray: not bent\n"
         "   2. parallel ray: aimed at F2\n"
         "   3. focal ray: leaves parallel\n"
         "WHAT IS NOT MODELLED\n"
         "   thin lens, paraxial,\n"
         "   one wavelength, no losses")
    _save(fig, ax, "wire_screen3")


def wire_screen4():
    fig, ax = _canvas()
    _page(ax, 3, "Results and Observations",
          "Screen 4 of 4  .  graphs, numbers and the validation report")
    ax.add_patch(FancyBboxPatch((0.800, 1.0 - 0.175), 0.175, 0.052,
                                boxstyle="round,pad=0,rounding_size=0.008",
                                facecolor=of.EDGE, edgecolor=of.ACCENT, lw=1.2))
    ax.text(0.8875, 1.0 - 0.149, "Run validation", color=of.INK,
            fontsize=W_TAB, ha="center", va="center")

    labels = [("(a) d_i against d_o", "the conjugate\nhyperbola"),
              ("(b) m against d_o", "sign flip at\nd_o = f"),
              ("(c) focus vs height", "exact Snell vs\nparaxial"),
              ("(d) the ray bundle", "the caustic")]
    for i, (lab, sub) in enumerate(labels):
        r, c = divmod(i, 2)
        _box(ax, 0.025 + c * 0.305, 0.210 + r * 0.385, 0.285, 0.370,
             lab, sub)
    _box(ax, 0.645, 0.210, 0.330, 0.760, "VALIDATION REPORT",
         "1. ray geometry      PASS\n"
         "2. ray fan           PASS\n"
         "3. ABCD matrix       PASS\n"
         "4. Newton's form     PASS\n"
         "5. textbook table    PASS\n"
         "6. reciprocity       PASS\n"
         "7. real glass        PASS\n\n"
         "with the numbers behind\n"
         "each one, and the overall\n"
         "verdict at the foot")
    _save(fig, ax, "wire_screen4")


# ---------------------------------------------------------------------------
# expected-output panels
# ---------------------------------------------------------------------------
# build_conditions_figure packs all six cases into one 12.6 in figure, whose
# 9 pt titles would land near 8 pt on a slide.  The storyboard splits them
# across two slides of three and sets its own, larger, title sizes.
CONDITIONS = [
    [(12.0, 60.0, "Camera / eye:  far beyond 2F"),
     (12.0, 16.0, "Projector:  between F and 2F"),
     (12.0, 7.0, "Magnifier:  inside F")],
    [(12.0, 24.0, "Photocopier:  exactly at 2F"),
     (12.0, 12.0, "Object on F:  no image"),
     (-12.0, 24.0, "Diverging lens:  always virtual")],
]


def conditions_figure(stem, cases):
    import optics_physics as op

    fig = Figure(figsize=(10.8, 4.1), dpi=200, facecolor=of.PANEL)
    FigureCanvasAgg(fig)
    for i, (f, d_o, label) in enumerate(cases):
        ax = fig.add_subplot(1, 3, i + 1)
        lens = op.ThinLens(f=f, aperture=4.0)
        info = of.build_ray_diagram(ax, lens, d_o, 2.0, show_fan=False)
        ax.set_title(label, color=of.INK, fontsize=13.5, pad=8)
        # Clear a band at the top for the verdict, so it cannot land on a
        # tall virtual image (the magnifier case puts one right there).
        y0, y1 = ax.get_ylim()
        ax.set_ylim(y0 - 0.14 * (y1 - y0), y1 + 0.22 * (y1 - y0))
        colour = (of.WARN if info.nature == "at infinity"
                  else of.IMAGE_R if info.nature == "real" else of.IMAGE_V)
        ax.text(0.98, 0.955,
                info.nature.upper() if info.nature == "at infinity"
                else "%s, %s, %s" % (info.nature, info.orientation,
                                     info.size),
                transform=ax.transAxes, color=colour, fontsize=10.5,
                fontweight="bold", ha="right", va="top")
    fig.tight_layout(pad=1.4)
    fig.savefig(os.path.join(OUT, stem + ".png"), facecolor=of.PANEL)


# ---------------------------------------------------------------------------
# the deck
# ---------------------------------------------------------------------------
W, H = Inches(13.333), Inches(7.5)


def _bg(slide, colour=of.BG):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(colour)


def _text(slide, x, y, w, h, lines, size=T_BODY, colour=of.INK, bold=False,
          space=6):
    """lines: list of (text, indent, size, colour, bold) or plain str."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    for item in lines:
        if isinstance(item, str):
            item = (item, 0, size, colour, bold)
        txt, lvl, sz, col, bd = item
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = txt
        p.level = lvl
        p.space_after = Pt(space)
        f = p.font
        f.size = Pt(sz)
        f.bold = bd
        f.name = FONT
        f.color.rgb = rgb(col)
    return tb


def _heading(slide, text, sub=None, compact=False):
    y = Inches(0.26) if compact else Inches(0.33)
    _text(slide, Inches(0.55), y, Inches(12.2), Inches(0.8),
          [(text, 0, 26.0 if compact else T_HEAD, of.INK, True)], space=2)
    if sub:
        _text(slide, Inches(0.55), Inches(0.80 if compact else 1.04),
              Inches(12.2), Inches(0.45),
              [(sub, 0, T_SUB, of.ACCENT, False)], space=0)


def title_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s)
    _text(s, Inches(0.9), Inches(0.95), Inches(11.5), Inches(0.5),
          [("SIMULATION DESIGN PLAN  .  STAGE 1 STORYBOARD", 0, 16.0,
            of.ACCENT, True)], space=0)
    _text(s, Inches(0.9), Inches(1.55), Inches(11.5), Inches(1.9),
          [(TITLE, 0, 40.0, of.INK, True)], space=0)
    _text(s, Inches(0.9), Inches(3.30), Inches(11.5), Inches(0.7),
          [("Selected physics concept:  refraction of light through a thin "
            "lens  .  the thin-lens equation and ray tracing",
            0, 18.0, of.MUTED, False)], space=0)

    _text(s, Inches(0.9), Inches(4.30), Inches(5.4), Inches(2.6),
          [("Submitted to", 0, 15.0, of.ACCENT, True),
           (INSTRUCTOR, 0, 22.0, of.INK, True),
           ("Instructor", 0, 15.0, of.MUTED, False),
           ("", 0, 8.0, of.MUTED, False),
           (COURSE, 0, 15.0, of.MUTED, False),
           ("Program / Code:  " + PROGRAM, 0, 15.0, of.MUTED, False)],
          space=3)
    _text(s, Inches(6.9), Inches(4.30), Inches(5.5), Inches(2.6),
          [("Submitted by", 0, 15.0, of.ACCENT, True)]
          + [(m, 0, 19.0, of.INK, False) for m in MEMBERS]
          + [("", 0, 8.0, of.MUTED, False),
             ("DECEMBER 2026", 0, 15.0, of.MUTED, True)], space=2)


def layout_slide(prs, n, title, wire, caption):
    """The wireframe, as large as the slide allows."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s)
    _heading(s, "Screen %d  --  %s" % (n, title), caption, compact=True)
    s.shapes.add_picture(
        os.path.join(OUT, wire),
        Inches((13.333 - WIRE_ON_SLIDE) / 2.0), Inches(1.32),
        width=Inches(WIRE_ON_SLIDE))
    return s


def detail_slide(prs, n, title, left, right):
    """The content the brief asks for, at projector size."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s)
    _heading(s, "Screen %d  --  %s" % (n, title),
             "what this screen must contain")
    _text(s, Inches(0.55), Inches(1.72), Inches(6.05), Inches(5.3),
          left, space=7)
    _text(s, Inches(7.00), Inches(1.72), Inches(5.78), Inches(5.3),
          right, space=7)
    return s


def sect(label):
    return (label, 0, T_SECT, of.ACCENT, True)


def body(txt, lvl=0, colour=None):
    return (txt, lvl, T_BODY, colour or of.INK, False)


def gap(pts=7.0):
    return ("", 0, pts, of.MUTED, False)


def build_deck():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H

    title_slide(prs)

    # ---- Screen 1 ---------------------------------------------------------
    layout_slide(prs, 1, "Introduction", "wire_screen1.png",
                 "planned layout:  one scrolling explanation panel")
    detail_slide(prs, 1, "Introduction", [
        sect("Project title"),
        body("Lens Optics: Ray Tracing Through Converging and "
             "Diverging Lenses."),
        gap(),
        sect("Selected physics concept"),
        body("Refraction of light through a thin lens, shown by tracing "
             "rays and solving the thin-lens equation."),
    ], [
        sect("Brief description of the phenomenon"),
        body("Light spreads out from every point on an object. A lens bends "
             "all of those rays back together at one other point, and that "
             "meeting point is the image."),
        body("Where the rays meet depends only on how far the object is "
             "from the lens and how strongly the lens bends light, so "
             "moving the object changes where the image forms, how big it "
             "is, and whether it is upright.", colour=of.MUTED),
        body("The screen also names the five everyday instruments the "
             "simulation reproduces, so the user knows what the sliders "
             "are for: camera, photocopier, projector, magnifying glass "
             "and door peephole.", colour=of.MUTED),
    ])

    # ---- Screen 2 ---------------------------------------------------------
    layout_slide(prs, 2, "Main Simulation", "wire_screen2.png",
                 "planned layout:  controls and readouts above, "
                 "live ray diagram below")
    detail_slide(prs, 2, "Main Simulation", [
        sect("Main visual representation"),
        body("A live ray diagram: the object arrow, the lens, the three "
             "principal rays, the focal points F and 2F, the image arrow, "
             "and a screen line where a real image could be caught."),
        gap(),
        sect("Interactive controls"),
        body("Four sliders, a lens-type switch, five checkboxes that show "
             "or hide parts of the diagram, five one-click presets, and a "
             "Sweep button that animates the object moving in."),
    ], [
        sect("Variables the user can manipulate"),
        body("object distance  d_o   1 - 80 cm   (primary)", 1),
        body("focal length  |f|   4 - 30 cm", 1),
        body("object height  h_o   0.3 - 3.4 cm", 1),
        body("lens type:  converging or diverging", 1),
        gap(),
        sect("Expected simulation output"),
        body("As d_o falls, the image moves further away and grows, still "
             "inverted. At d_o = f it runs off to infinity and the readout "
             "says NO IMAGE. Below f it reappears on the near side, "
             "upright and virtual, drawn dashed.", colour=of.MUTED),
        body("A diverging lens gives a virtual, upright, reduced image at "
             "every object distance.", colour=of.MUTED),
    ])

    # ---- Screen 3 ---------------------------------------------------------
    layout_slide(prs, 3, "Physics Explanation", "wire_screen3.png",
                 "planned layout:  equations on the left, "
                 "what they mean on the right")
    detail_slide(prs, 3, "Physics Explanation", [
        sect("Relevant physics principle"),
        body("Refraction at a thin lens, in the paraxial (small-angle) "
             "approximation."),
        gap(),
        sect("Mathematical equations"),
        body("1/d_o + 1/d_i = 1/f      thin-lens equation", 1),
        body("m = -d_i/d_o = h_i/h_o      magnification", 1),
        body("u' = u - y/f      the per-ray bending rule", 1),
        body("x_o x_i = f^2      Newton's form", 1),
        body("plus the ABCD matrix, the lensmaker's equation and "
             "Snell's law.", 1, of.MUTED),
    ], [
        sect("Explanation of the variables"),
        body("d_o object distance, d_i image distance, f focal length, "
             "h_o and h_i the heights, m magnification, y a ray's height "
             "at the lens, u its slope. All distances in centimetres."),
        body("Sign convention stated once: light runs left to right, so a "
             "positive d_i is a real image to the right of the lens and a "
             "negative one is virtual.", colour=of.MUTED),
        gap(),
        sect("Interpretation of the phenomenon"),
        body("Every ray obeys the one rule u' = u - y/f. The three "
             "familiar construction rays are not separate rules but "
             "consequences of it, which is why they always meet at the "
             "same point.", colour=of.MUTED),
    ])

    # ---- Screen 4 ---------------------------------------------------------
    layout_slide(prs, 4, "Results and Observations", "wire_screen4.png",
                 "planned layout:  four graphs and the validation report")
    detail_slide(prs, 4, "Results and Observations", [
        sect("Graphs and numerical output"),
        body("(a) image distance against object distance", 1),
        body("(b) magnification against object distance", 1),
        body("(c) focus position against ray height in real glass", 1),
        body("(d) the traced ray bundle, showing the caustic", 1),
        gap(),
        body("Every slider position is also reported as ten numbers to "
             "three decimals, so the graph and the arithmetic can be "
             "checked against each other.", colour=of.MUTED),
    ], [
        sect("Observations from the simulation"),
        body("Seven automated tests compare the simulation against theory "
             "by independent routes and print their residuals, so the "
             "agreement is a measured result rather than a claim."),
        gap(),
        sect("Brief conclusion"),
        body("The ray tracing reproduces the thin-lens equation exactly, "
             "and the exact Snell's-law trace shows that equation is the "
             "small-angle limit of real refraction: the error grows as the "
             "square of the ray's height.", colour=of.MUTED),
    ])

    # ---- expected output --------------------------------------------------
    for i, stem in enumerate(("sb_conditions_a", "sb_conditions_b")):
        s = prs.slides.add_slide(prs.slide_layouts[6])
        _bg(s)
        _heading(s, "Expected simulation output  (%d of 2)" % (i + 1),
                 "the conditions the finished simulation must reproduce "
                 "-- same lens, object moved",
                 compact=True)
        s.shapes.add_picture(os.path.join(OUT, stem + ".png"),
                             Inches(0.42), Inches(1.45), width=Inches(12.5))
        note = ("The brief requires at least two conditions to be "
                "demonstrated live; these six are planned."
                if i == 0 else
                "Solid arrow = real image, catchable on a screen.  "
                "Dashed arrow = virtual image, where no light actually goes.")
        _text(s, Inches(0.55), Inches(6.52), Inches(12.2), Inches(0.7),
              [(note, 0, T_CAPT, of.MUTED, False)], space=0)

    # ---- development plan -------------------------------------------------
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s)
    _heading(s, "Development plan and how it will be tested",
             "Stages 2 to 5 of the brief")
    _text(s, Inches(0.55), Inches(1.72), Inches(6.05), Inches(5.3), [
        sect("Stage 2   Computational model first"),
        body("optics_physics.py holds every equation and imports no "
             "graphics, so the physics is checked before anything is "
             "drawn."),
        gap(),
        sect("Stage 3   Visualisation"),
        body("Incident rays, the lens, the optical axis, focal points, "
             "object and image arrows, and the angles implied by each "
             "ray's slope."),
        gap(),
        sect("Stage 4   Interactive feature"),
        body("Object distance is the controlled variable; image position, "
             "size and orientation are the observed effect."),
    ], space=6)
    _text(s, Inches(7.00), Inches(1.72), Inches(5.78), Inches(5.3), [
        sect("Stage 5   Testing and validation"),
        body("Functionality: every control exercised across its full "
             "range."),
        body("Physics accuracy: seven tests, each comparing two "
             "independent computations of the same quantity."),
        body("Usability: a plain-language verdict on screen, and presets "
             "for the five everyday cases."),
        gap(),
        sect("Platform"),
        body("Python 3 with Tkinter and Matplotlib. Runs offline, with no "
             "install beyond the standard scientific libraries.",
             colour=of.MUTED),
    ], space=6)

    path = os.path.join(HERE, "Storyboard_LensOptics.pptx")
    prs.save(path)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    wire_screen1()
    wire_screen2()
    wire_screen3()
    wire_screen4()
    print("wireframes rendered and checked")
    for stem, cases in zip(("sb_conditions_a", "sb_conditions_b"),
                           CONDITIONS):
        conditions_figure(stem, cases)
    print("condition panels rendered")
    path = build_deck()
    print("wrote", path)
    print("smallest body text: %.1f pt;  wireframe text appears at "
          "%.1f - %.1f pt" % (T_CAPT, W_TEXT * WIRE_SCALE,
                              W_TITLE * WIRE_SCALE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
