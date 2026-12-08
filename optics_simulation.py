#!/usr/bin/env python3
"""
Lens Optics: ray tracing through converging and diverging lenses
================================================================

Run with:   python3 optics_simulation.py

Four screens, matching the storyboard required by the project brief:

    1. Introduction            what the phenomenon is, and where you meet it
    2. Main Simulation         the live ray diagram and its controls
    3. Physics Explanation     the equations and what each symbol means
    4. Results and Observations  graphs, the validation report, conclusions

This file is PRESENTATION ONLY.  Every number it shows comes from
`optics_physics`, and every figure from `optics_figures`, so the picture on
screen and the report in the terminal can never disagree.
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import optics_physics as op
import optics_validation as validation
from optics_figures import (ACCENT, AXIS, BG, EDGE, GLASS, IMAGE_R, IMAGE_V,
                            INK, MUTED, OBJECT, PANEL, RAY_CEN, RAY_FAN,
                            RAY_FOC, RAY_PAR, WARN, build_equations_figure,
                            build_results_figure, style_axes)

# The layout is designed at this size and capped to fit a smaller screen.
# The height is what a full-size diagram plus the panels below it need; a
# screen with less simply gets a shorter diagram.
WIN_W, WIN_H = 1320, 1040
MIN_W, MIN_H = 1000, 620
CANVAS_W, CANVAS_H = 920, 390      # ray-diagram canvas, in pixels
CANVAS_MIN_H = 230                 # it never shrinks below this
PLOT_W, PLOT_H = 4.2, 3.1          # Matplotlib panel, in inches
FRAME_MS = 30

# Font families are resolved at start-up by resolve_fonts(), because DejaVu
# ships with most Linux distributions but with neither Windows nor macOS.
SANS = "DejaVu Sans"
MONOF = "DejaVu Sans Mono"
MONO = (MONOF, 10)
MONO_SM = (MONOF, 9)


def resolve_fonts(root) -> None:
    """Choose font families that actually exist on this machine.

    Tk substitutes silently for a family it does not have, and the
    substitute for a missing monospace face is proportional -- which would
    pull the columns of the validation report on Screen 4 out of line.  So
    the first family that is present is picked here instead, and Tk is never
    asked for one it cannot supply.
    """
    global SANS, MONOF, MONO, MONO_SM
    have = {f.lower() for f in tkfont.families(root)}

    def first(names, fallback):
        for name in names:
            if name.lower() in have:
                return name
        return tkfont.nametofont(fallback).cget("family")

    SANS = first(["DejaVu Sans", "Segoe UI", "Helvetica Neue", "Arial"],
                 "TkDefaultFont")
    MONOF = first(["DejaVu Sans Mono", "Consolas", "Menlo", "Courier New"],
                  "TkFixedFont")
    MONO, MONO_SM = (MONOF, 10), (MONOF, 9)


def fit_to_screen(root) -> str:
    """Shrink the layout if the screen cannot hold it, and centre it.

    The design size assumes a desktop monitor.  A 1366x768 laptop, or a
    projector at 1024x768, is shorter than that, and a window taller than
    the screen loses its bottom edge to the desktop.  The window is capped
    at what the screen can show; inside it the ray diagram gives up its
    space first (it expands, so it also takes any space going spare) and
    the panels below scroll if what is left is still not enough.

    Returns the geometry string for the window.
    """
    global CANVAS_W, PLOT_W, PLOT_H
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    w, h = min(WIN_W, sw - 60), min(WIN_H, sh - 110)
    if w < WIN_W:
        # Width is the only thing worth scaling: height is handled by the
        # diagram giving up space and the panels scrolling.
        k = w / WIN_W
        CANVAS_W = int(CANVAS_W * k)
        PLOT_W, PLOT_H = PLOT_W * k, PLOT_H * k
    root.minsize(min(MIN_W, w), min(MIN_H, h))
    return "%dx%d+%d+%d" % (w, h, max(0, (sw - w) // 2), max(0, (sh - h) // 3))


APERTURE = 4.0          # half-height of the lens [cm], fixed
H_O_MAX = 3.4           # object height is kept inside the aperture [cm]


class ScrollColumn(ttk.Frame):
    """A panel that grows a scrollbar only when it is given too little room.

    pack() does not scroll what does not fit, it hides it: on a laptop
    screen the preset buttons at the foot of the controls simply disappear,
    with nothing to say they are there.  A panel that must stay reachable on
    every screen goes in one of these instead.  It asks for its natural
    size, so on a large screen the scrollbar never appears.

    Use `.body` as the parent of the panel's contents.
    """

    MAX_NATURAL_H = 700     # never demand more height than a laptop has

    def __init__(self, parent, padding=12):
        super().__init__(parent, style="Root.TFrame")
        self._scrolling = False     # is the scrollbar packed?
        self._view = tk.Canvas(self, bg=PANEL, highlightthickness=0,
                               bd=0, width=10, height=10)
        self._bar = ttk.Scrollbar(self, orient="vertical",
                                  command=self._view.yview)
        self._view.configure(yscrollcommand=self._bar.set)
        self._view.pack(side="left", fill="both", expand=True)

        self.body = ttk.Frame(self._view, style="Panel.TFrame",
                              padding=padding)
        self._window = self._view.create_window(0, 0, window=self.body,
                                                anchor="nw")
        self.body.bind("<Configure>", self._body_changed)
        self._view.bind("<Configure>", self._view_changed)
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(seq, self._wheel, add="+")

    def _body_changed(self, _event=None):
        """Ask for the body's natural size; report it as the scrollregion."""
        self._view.configure(
            scrollregion=self._view.bbox("all"),
            width=self.body.winfo_reqwidth(),
            height=min(self.body.winfo_reqheight(), self.MAX_NATURAL_H))
        self._update_bar()

    def _view_changed(self, event):
        self._view.itemconfigure(self._window, width=event.width)
        self._update_bar()

    def _update_bar(self):
        """Show the scrollbar exactly while the body does not fit.

        The packed state is tracked here rather than read back with
        winfo_ismapped(), which reports false for every widget until the
        window itself is on screen -- early in the build that would leave a
        scrollbar packed and never taken away again.
        """
        short = self.body.winfo_reqheight() > self._view.winfo_height()
        if short and not self._scrolling:
            self._bar.pack(side="right", fill="y")
            self._scrolling = True
        elif not short and self._scrolling:
            self._bar.pack_forget()
            self._view.yview_moveto(0.0)
            self._scrolling = False

    def _wheel(self, event):
        """Scroll only when the pointer is over this column."""
        if not self._scrolling:
            return
        widget = self.winfo_containing(event.x_root, event.y_root)
        while widget is not None:
            if widget is self:
                break
            widget = getattr(widget, "master", None)
        else:
            return
        self._view.yview_scroll(self.wheel_step(event), "units")

    @staticmethod
    def wheel_step(event) -> int:
        """Lines to scroll, from either wheel convention.

        Windows and macOS deliver <MouseWheel> carrying a delta -- +120 per
        notch upward on Windows, small signed numbers on macOS.  X11
        delivers button 4 for up and button 5 for down and no delta at all.
        Only the sign is used, so one notch is one step on every platform.
        """
        if event.num == 4:
            return -1
        if event.num == 5:
            return 1
        return -1 if event.delta > 0 else 1


class ParamSlider(ttk.Frame):
    """One physical parameter: name, slider, live value, unit."""

    def __init__(self, parent, text, lo, hi, init, unit="",
                 fmt="{:.2f}", integer=False, command=None):
        super().__init__(parent, style="Panel.TFrame")
        self.lo, self.hi = lo, hi
        self.fmt, self.unit, self.integer = fmt, unit, integer
        self._command = command

        self.var = tk.DoubleVar(value=init)
        header = ttk.Frame(self, style="Panel.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text=text, style="Param.TLabel").pack(side="left")
        self.readout = ttk.Label(header, text="", style="Value.TLabel")
        self.readout.pack(side="right")

        self.scale = ttk.Scale(self, from_=lo, to=hi, variable=self.var,
                               orient="horizontal", command=self._changed)
        self.scale.pack(fill="x", pady=(1, 5))
        self._refresh()

    @property
    def value(self):
        v = self.var.get()
        return int(round(v)) if self.integer else float(v)

    def set(self, v):
        self.var.set(v)
        self._refresh()

    def _refresh(self):
        self.readout.configure(
            text=f"{self.fmt.format(self.value)} {self.unit}".strip())

    def _changed(self, _evt=None):
        self._refresh()
        if self._command:
            self._command()


# ---------------------------------------------------------------------------
# Screen 1 -- Introduction
# ---------------------------------------------------------------------------
class IntroScreen(ttk.Frame):
    TITLE = "Lens Optics: Ray Tracing Through Converging and Diverging Lenses"

    TEXT = """\
WHAT THIS SIMULATION SHOWS

A lens takes the light spreading out from a point on an object and bends it
back together at another point. Do that for every point on the object and you
get an image. This simulation draws that happening, ray by ray, and lets you
move the object to watch the image move, flip, grow and vanish.

THE ONE RULE BEHIND EVERYTHING ON SCREEN

A thin lens bends a ray by an amount that depends only on how far from the
centre the ray crosses it:

        u' = u - y/f

where u is the ray's slope coming in, u' its slope going out, y the height at
which it crosses the lens, and f the focal length. That single line is applied
to every ray you see. Nothing else is hard-coded: the famous construction rays
behave the way they do because of this rule, not because they were told to.

WHY THE RAYS MEET

A ray crossing at the centre (y = 0) is not bent at all. A ray crossing high up
is bent down hard. A ray crossing low is bent up hard. The further from the
axis a ray crosses, the more it is turned back toward the axis -- and the
amount is exactly right for all of them to arrive at the same place. That
meeting point is the image.

REAL AND VIRTUAL IMAGES

If the rays actually cross after the lens, light is really there and you could
catch it on a sheet of paper. That is a REAL image, and it is always upside
down.

If the rays leave the lens still spreading apart, they never cross. Trace them
backwards and the extensions meet on the near side instead. Your eye follows
those straight lines and sees an image that no light ever reached. That is a
VIRTUAL image, always right way up, and no paper will catch it. The dashed
lines in the simulation are those backward extensions.

WHERE YOU ALREADY USE THIS

    camera, eye             object far away, small inverted real image
    projector               object just outside F, big inverted real image
    photocopier             object at 2F, same-size inverted real image
    magnifying glass        object inside F, big upright virtual image
    peephole, myopia        diverging lens, small upright virtual image

All five are the same lens equation with the object in a different place. You
can reproduce every one of them on Screen 2 by moving a single slider.

WHAT TO TRY FIRST

Open Screen 2 and drag the OBJECT DISTANCE slider slowly from right to left.
Watch the image rush away from the lens, fly off the screen as the object
passes the focal point, and reappear on the other side the right way up.
"""

    def __init__(self, parent):
        super().__init__(parent, style="Root.TFrame")
        wrap = ttk.Frame(self, style="Root.TFrame")
        wrap.pack(fill="both", expand=True, padx=26, pady=20)

        ttk.Label(wrap, text=self.TITLE, style="H1.TLabel").pack(anchor="w")
        ttk.Label(wrap, text="Physics 102L  .  Simulation Project  .  "
                             "Screen 1 of 4",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 14))

        box = tk.Text(wrap, wrap="word", font=MONO, bg=PANEL, fg=INK,
                      relief="flat", padx=18, pady=14, highlightthickness=1,
                      highlightbackground=EDGE, insertbackground=INK)
        box.pack(fill="both", expand=True)
        box.insert("1.0", self.TEXT)

        box.tag_configure("head", foreground=ACCENT,
                          font=(MONOF, 10, "bold"))
        box.tag_configure("rule", foreground=OBJECT,
                          font=(MONOF, 11, "bold"))
        for i, line in enumerate(self.TEXT.split("\n"), start=1):
            stripped = line.strip()
            if stripped and stripped == stripped.upper() and len(stripped) > 6:
                box.tag_add("head", f"{i}.0", f"{i}.end")
            if "u' = u - y/f" in line:
                box.tag_add("rule", f"{i}.0", f"{i}.end")
        box.configure(state="disabled")


# ---------------------------------------------------------------------------
# Screen 2 -- Main Simulation
# ---------------------------------------------------------------------------
class SimulationScreen(ttk.Frame):
    """The live ray diagram, its controls, and the numbers behind it."""

    READOUTS = [
        ("f", "focal length  f", "cm"),
        ("d_o", "object distance  d_o", "cm"),
        ("d_i", "image distance  d_i", "cm"),
        ("m", "magnification  m", ""),
        ("h_o", "object height  h_o", "cm"),
        ("h_i", "image height  h_i", "cm"),
        ("x_o", "x_o = d_o - f", "cm"),
        ("x_i", "x_i = d_i - f", "cm"),
        ("newton", "x_o x_i   (= f^2)", "cm^2"),
        ("fsq", "f^2", "cm^2"),
    ]

    def __init__(self, parent):
        super().__init__(parent, style="Root.TFrame")
        self.animating = False
        self.anim_dir = -1.0
        self._after_id = None
        self._last_f = None

        self.cw, self.ch = CANVAS_W, CANVAS_H

        outer = ttk.Frame(self, style="Root.TFrame")
        outer.pack(fill="both", expand=True, padx=12, pady=10)

        # ---- the ray diagram -------------------------------------------
        # It asks for the smallest useful size and expands into whatever the
        # controls below it leave over, so the window fits any screen and a
        # bigger window simply means a bigger diagram.
        self.canvas = tk.Canvas(outer, width=CANVAS_W, height=CANVAS_MIN_H,
                                bg=PANEL, highlightthickness=1,
                                highlightbackground=EDGE)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._canvas_resized)

        lower = ttk.Frame(outer, style="Root.TFrame")
        lower.pack(fill="x", pady=(10, 0))

        self._build_controls(lower)
        self._build_readouts(lower)
        self._build_plot(lower)

        self.redraw()

    def _canvas_resized(self, event):
        if (event.width, event.height) != (self.cw, self.ch):
            self.redraw()

    # -- construction ----------------------------------------------------
    def _build_controls(self, parent):
        host = ScrollColumn(parent)
        host.pack(side="left", fill="y", padx=(0, 10))
        col = host.body
        ttk.Label(col, text="CONTROLS", style="H3.TLabel").pack(anchor="w")

        self.kind_var = tk.StringVar(value="converging")
        kind = ttk.Frame(col, style="Panel.TFrame")
        kind.pack(fill="x", pady=(8, 6))
        for text, val in (("converging  (convex, f > 0)", "converging"),
                          ("diverging  (concave, f < 0)", "diverging")):
            ttk.Radiobutton(kind, text=text, value=val,
                            variable=self.kind_var,
                            command=self.redraw,
                            style="Panel.TRadiobutton").pack(anchor="w")

        self.s_f = ParamSlider(col, "focal length  |f|", 4.0, 30.0, 12.0,
                               "cm", command=self.redraw)
        self.s_f.pack(fill="x", pady=(6, 0))
        self.s_do = ParamSlider(col, "OBJECT DISTANCE  d_o", 1.0, 80.0, 36.0,
                                "cm", command=self.redraw)
        self.s_do.pack(fill="x")
        self.s_ho = ParamSlider(col, "object height  h_o", 0.3, H_O_MAX, 2.0,
                                "cm", command=self.redraw)
        self.s_ho.pack(fill="x")

        ttk.Separator(col, orient="horizontal").pack(fill="x", pady=8)

        self.v_principal = tk.BooleanVar(value=True)
        self.v_fan = tk.BooleanVar(value=False)
        self.v_focal = tk.BooleanVar(value=True)
        self.v_screen = tk.BooleanVar(value=True)
        self.v_labels = tk.BooleanVar(value=True)
        for text, var in (("3 principal rays", self.v_principal),
                          ("fan of extra rays", self.v_fan),
                          ("focal points F and 2F", self.v_focal),
                          ("screen at the image", self.v_screen),
                          ("labels and distances", self.v_labels)):
            ttk.Checkbutton(col, text=text, variable=var,
                            command=self.redraw,
                            style="Panel.TCheckbutton").pack(anchor="w")

        ttk.Separator(col, orient="horizontal").pack(fill="x", pady=8)

        self.s_speed = ParamSlider(col, "sweep speed", 0.1, 3.0, 1.0,
                                   "cm/frame", command=None)
        self.s_speed.pack(fill="x")

        btns = ttk.Frame(col, style="Panel.TFrame")
        btns.pack(fill="x", pady=(4, 0))
        self.btn_anim = ttk.Button(btns, text="Sweep the object",
                                   command=self.toggle_animate)
        self.btn_anim.pack(side="left")
        ttk.Button(btns, text="Reset",
                   command=self.reset).pack(side="left", padx=6)

        ttk.Label(col, text="Presets", style="Param.TLabel").pack(
            anchor="w", pady=(10, 2))
        pre = ttk.Frame(col, style="Panel.TFrame")
        pre.pack(fill="x")
        presets = [("Camera", "converging", 12.0, 60.0),
                   ("Copier", "converging", 12.0, 24.0),
                   ("Projector", "converging", 12.0, 16.0),
                   ("Magnifier", "converging", 12.0, 7.0),
                   ("Peephole", "diverging", 12.0, 24.0)]
        for i, (name, kind_v, fv, dov) in enumerate(presets):
            ttk.Button(pre, text=name, width=10,
                       command=lambda k=kind_v, a=fv, b=dov:
                       self.apply_preset(k, a, b)
                       ).grid(row=i // 2, column=i % 2, padx=2, pady=2)

    def _build_readouts(self, parent):
        host = ScrollColumn(parent)
        host.pack(side="left", fill="y", padx=(0, 10))
        col = host.body
        ttk.Label(col, text="MEASUREMENTS", style="H3.TLabel").pack(anchor="w")

        grid = ttk.Frame(col, style="Panel.TFrame")
        grid.pack(fill="x", pady=(8, 0))
        self.out = {}
        for r, (key, label, unit) in enumerate(self.READOUTS):
            ttk.Label(grid, text=label, style="Param.TLabel").grid(
                row=r, column=0, sticky="w", pady=1)
            v = ttk.Label(grid, text="--", style="Value.TLabel")
            v.grid(row=r, column=1, sticky="e", padx=(14, 4))
            ttk.Label(grid, text=unit, style="Unit.TLabel").grid(
                row=r, column=2, sticky="w")
            self.out[key] = v

        ttk.Separator(col, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(col, text="IMAGE", style="H3.TLabel").pack(anchor="w")
        self.lbl_nature = ttk.Label(col, text="", style="Verdict.TLabel")
        self.lbl_nature.pack(anchor="w", pady=(6, 0))
        self.lbl_case = ttk.Label(col, text="", style="Note.TLabel",
                                  wraplength=250, justify="left")
        self.lbl_case.pack(anchor="w", pady=(4, 0))
        self.lbl_check = ttk.Label(col, text="", style="Note.TLabel",
                                   wraplength=250, justify="left")
        self.lbl_check.pack(anchor="w", pady=(8, 0))

    def _build_plot(self, parent):
        col = ttk.Frame(parent, style="Panel.TFrame", padding=8)
        col.pack(side="left", fill="both", expand=True)
        self.fig = Figure(figsize=(PLOT_W, PLOT_H), dpi=100,
                          facecolor=PANEL)
        self.ax = self.fig.add_subplot(111)
        self.plot_canvas = FigureCanvasTkAgg(self.fig, master=col)
        self.plot_canvas.get_tk_widget().pack(fill="both", expand=True)
        self.fig.subplots_adjust(left=0.17, right=0.97, top=0.90, bottom=0.17)

    # -- state -----------------------------------------------------------
    def lens(self) -> op.ThinLens:
        sign = 1.0 if self.kind_var.get() == "converging" else -1.0
        return op.ThinLens(f=sign * self.s_f.value, aperture=APERTURE)

    def apply_preset(self, kind, f, d_o):
        self.kind_var.set(kind)
        self.s_f.set(f)
        self.s_do.set(d_o)
        self.redraw()

    def reset(self):
        self.stop_animate()
        self.kind_var.set("converging")
        self.s_f.set(12.0)
        self.s_do.set(36.0)
        self.s_ho.set(2.0)
        self.redraw()

    # -- animation -------------------------------------------------------
    def toggle_animate(self):
        if self.animating:
            self.stop_animate()
        else:
            self.animating = True
            self.btn_anim.configure(text="Pause sweep")
            self._tick()

    def stop_animate(self):
        self.animating = False
        self.btn_anim.configure(text="Sweep the object")
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _tick(self):
        if not self.animating:
            return
        step = self.s_speed.value * self.anim_dir
        d = self.s_do.value + step
        if d <= self.s_do.lo:
            d = self.s_do.lo
            self.anim_dir = 1.0
        elif d >= self.s_do.hi:
            d = self.s_do.hi
            self.anim_dir = -1.0
        self.s_do.set(d)
        self.redraw()
        self._after_id = self.after(FRAME_MS, self._tick)

    # -- view mapping ----------------------------------------------------
    def _view(self):
        """Pixels per cm horizontally and vertically, plus the origin.

        The horizontal and vertical scales are deliberately different: an
        optical bench is long and thin, and at a common scale the heights
        would be invisible.  Textbook ray diagrams do the same, and the
        canvas says so.
        """
        lens = self.lens()
        af = abs(lens.f)
        d_o = self.s_do.value
        d_i = op.image_distance(lens.f, d_o)
        h_o = self.s_ho.value
        h_i = op.image_height(lens.f, d_o, h_o)

        # The object must ALWAYS fit, so its requirement is never capped.
        # Only the image's demand is capped: a far-off image is reported in
        # words instead of shrinking everything else to nothing.
        need_x = [d_o * 1.16, af * 2.6]
        if math.isfinite(d_i):
            need_x.append(min(abs(d_i) * 1.16, af * 5.0))
        x_half = max(need_x)

        need_y = [lens.aperture * 1.28, abs(h_o) * 1.5]
        # Only make room for the image arrow if it is actually going to be
        # drawn; otherwise a huge off-screen image would flatten the scene.
        if math.isfinite(h_i) and abs(d_i) <= x_half:
            need_y.append(min(abs(h_i) * 1.15, lens.aperture * 4.0))
        y_half = max(need_y)

        sx = (self.cw / 2.0 - 52.0) / x_half
        sy = (self.ch / 2.0 - 46.0) / y_half
        return sx, sy, self.cw / 2.0, self.ch / 2.0 + 10.0, x_half, y_half

    def _px(self, x, y, sx, sy, cx, cy):
        return cx + x * sx, cy - y * sy

    # -- drawing ---------------------------------------------------------
    def redraw(self):
        # The canvas expands with the window, so its size is read back here
        # rather than assumed; before the first layout Tk reports 1 pixel.
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.cw = width if width > 1 else CANVAS_W
        self.ch = max(height if height > 1 else CANVAS_H, CANVAS_MIN_H)

        lens = self.lens()
        d_o = self.s_do.value
        h_o = self.s_ho.value
        info = op.classify(lens, d_o, h_o)
        self._draw_scene(lens, d_o, h_o, info)
        self._update_readouts(lens, d_o, h_o, info)
        self._update_plot(lens, d_o, info)

    def _draw_scene(self, lens, d_o, h_o, info):
        c = self.canvas
        c.delete("all")
        sx, sy, cx, cy, x_half, y_half = self._view()
        px = lambda x, y: self._px(x, y, sx, sy, cx, cy)

        # optical axis
        c.create_line(10, cy, self.cw - 10, cy, fill=AXIS, width=1)

        if self.v_focal.get():
            self._draw_focal_marks(lens, px, cy, x_half)

        self._draw_rays(lens, d_o, h_o, info, px, x_half, sx, sy, cx, cy)
        self._draw_lens(lens, sx, sy, cx, cy)
        self._draw_object(d_o, h_o, px, cy)
        self._draw_image(lens, d_o, h_o, info, px, cy, x_half, sx, cx)
        self._draw_verdict(lens, info)

        c.create_text(self.cw - 12, self.ch - 10,
                      text="vertical scale exaggerated %.1fx  .  "
                           "horizontal %.1f px/cm" % (sy / sx, sx),
                      fill=MUTED, font=(SANS, 8), anchor="se")

    def _draw_focal_marks(self, lens, px, cy, x_half):
        c = self.canvas
        f = lens.f
        for mult, name in ((1.0, "F"), (2.0, "2F")):
            for sign in (-1.0, 1.0):
                x = sign * mult * abs(f)
                if abs(x) > x_half:
                    continue
                X, _ = px(x, 0.0)
                c.create_line(X, cy - 5, X, cy + 5, fill=AXIS, width=1)
                c.create_oval(X - 2.5, cy - 2.5, X + 2.5, cy + 2.5,
                              fill=AXIS, outline="")
                c.create_text(X, cy + 16, text=name, fill=MUTED,
                              font=(SANS, 8))
        # which side the true focal points are on depends on the sign of f
        Xf, _ = px(lens.back_focus(), 0.0)
        c.create_text(Xf, cy + 29, text="F2", fill=ACCENT,
                      font=(SANS, 8, "bold"))
        Xf1, _ = px(lens.front_focus(), 0.0)
        c.create_text(Xf1, cy + 29, text="F1", fill=ACCENT,
                      font=(SANS, 8, "bold"))

    def _draw_lens(self, lens, sx, sy, cx, cy):
        c = self.canvas
        h = lens.aperture
        n = 26
        bulge = 11.0
        left, right = [], []
        for i in range(n + 1):
            t = -1.0 + 2.0 * i / n
            py = cy - (t * h) * sy
            s = (1.0 - t * t) * bulge
            if lens.converging:
                left.append((cx - s, py))
                right.append((cx + s, py))
            else:
                left.append((cx - bulge + s, py))
                right.append((cx + bulge - s, py))
        poly = left + list(reversed(right))
        flat = [v for pt in poly for v in pt]
        c.create_polygon(flat, fill=GLASS, outline=GLASS, width=1,
                         stipple="gray25")
        c.create_line([v for pt in left for v in pt], fill=GLASS, width=2)
        c.create_line([v for pt in right for v in pt], fill=GLASS, width=2)
        top = cy - h * sy
        c.create_text(cx, top - 14,
                      text="%s lens   f = %+.2f cm"
                           % (lens.kind.upper(), lens.f),
                      fill=GLASS, font=(SANS, 9, "bold"))

    def _draw_object(self, d_o, h_o, px, cy):
        c = self.canvas
        X, Y = px(-d_o, h_o)
        Xb, _ = px(-d_o, 0.0)
        c.create_line(Xb, cy, X, Y, fill=OBJECT, width=3, arrow="last",
                      arrowshape=(11, 13, 5))
        if self.v_labels.get():
            c.create_text(X, Y - 13, text="OBJECT", fill=OBJECT,
                          font=(SANS, 9, "bold"))
            c.create_text(Xb, cy + 16, text="%.1f cm" % d_o, fill=OBJECT,
                          font=(SANS, 8))

    def _draw_image(self, lens, d_o, h_o, info, px, cy, x_half, sx, cx):
        c = self.canvas
        if info.nature == "at infinity":
            c.create_text(self.cw - 20, cy - 60,
                          text="rays leave parallel\nno image forms",
                          fill=WARN, font=(SANS, 10, "bold"),
                          anchor="e", justify="right")
            return

        d_i, h_i = info.d_i, info.h_i
        colour = IMAGE_R if info.nature == "real" else IMAGE_V

        if abs(d_i) > x_half:
            edge = self.cw - 18 if d_i > 0 else 18
            c.create_text(edge, cy - 46,
                          text="image at d_i = %.0f cm\n(off screen %s)"
                               % (d_i, "to the right" if d_i > 0 else
                                  "to the left"),
                          fill=colour, font=(SANS, 9, "bold"),
                          anchor="e" if d_i > 0 else "w", justify="center")
            return

        X, Y = px(d_i, h_i)
        Xb, _ = px(d_i, 0.0)
        kw = {"fill": colour, "width": 3, "arrow": "last",
              "arrowshape": (11, 13, 5)}
        if info.nature != "real":
            kw["dash"] = (5, 3)
        c.create_line(Xb, cy, X, Y, **kw)

        if self.v_screen.get() and info.projectable:
            top = cy - 0.92 * (self.ch / 2 - 46)
            bot = cy + 0.92 * (self.ch / 2 - 46)
            c.create_line(Xb, top, Xb, bot, fill=IMAGE_R, width=2,
                          dash=(2, 4))
            c.create_text(Xb + 6, top + 2, text="screen", fill=IMAGE_R,
                          font=(SANS, 8), anchor="nw")

        if self.v_labels.get():
            label = "REAL IMAGE" if info.nature == "real" else "VIRTUAL IMAGE"
            c.create_text(X, Y + (14 if h_i < 0 else -13), text=label,
                          fill=colour, font=(SANS, 9, "bold"))
            c.create_text(Xb, cy - 16 if h_i < 0 else cy + 16,
                          text="%.1f cm" % abs(d_i), fill=colour,
                          font=(SANS, 8))

    def _draw_rays(self, lens, d_o, h_o, info, px, x_half, sx, sy, cx, cy):
        c = self.canvas
        colours = {"parallel": RAY_PAR, "central": RAY_CEN, "focal": RAY_FOC}
        missed = False

        if self.v_fan.get():
            for ray in op.ray_fan(lens, d_o, h_o, x_half, count=11):
                self._stroke(ray, RAY_FAN, 1, px, dash=())

        if self.v_principal.get():
            for ray in op.principal_rays(lens, d_o, h_o, x_half):
                y_lens = ray.solid[1][1]
                outside = abs(y_lens) > lens.aperture
                missed = missed or outside
                self._stroke(ray, colours.get(ray.key, RAY_FAN),
                             1 if outside else 2, px,
                             dash=(3, 3) if outside else (),
                             faded=outside)

        if missed and self.v_labels.get():
            c.create_text(12, self.ch - 10,
                          text="dotted construction ray crosses outside the "
                               "glass -- a real lens this size could not use it",
                          fill=MUTED, font=(SANS, 8), anchor="sw")

    def _stroke(self, ray, colour, width, px, dash=(), faded=False):
        c = self.canvas
        pts = [px(x, y) for x, y in ray.solid]
        flat = [v for pt in pts for v in pt]
        # Tk wants the string "none", not Python None, and it rejects an empty
        # dash pattern -- so only pass each option when it is actually wanted.
        kw = {"fill": colour, "width": width,
              "arrow": "none" if faded else "last",
              "arrowshape": (9, 11, 4)}
        if dash:
            kw["dash"] = dash
        c.create_line(flat, **kw)
        if ray.dashed:
            dpts = [px(x, y) for x, y in ray.dashed]
            c.create_line([v for pt in dpts for v in pt], fill=colour,
                          width=1, dash=(4, 4))

    def _draw_verdict(self, lens, info):
        c = self.canvas
        if info.nature == "at infinity":
            text = "NO IMAGE  .  object sits exactly on the focal point"
            colour = WARN
            sub = "The rays leave the lens parallel, so they never meet."
        else:
            colour = IMAGE_R if info.nature == "real" else IMAGE_V
            text = "%s IMAGE  .  %s  .  %.2fx %s" % (
                info.nature.upper(), info.orientation.upper(),
                abs(info.m), info.size)
            sub = "%s  --  this is how a %s works" % (info.case, info.use)
        c.create_text(12, 10, text=text, fill=colour, anchor="nw",
                      font=(SANS, 13, "bold"))
        c.create_text(12, 32, text=sub, fill=MUTED, anchor="nw",
                      font=(SANS, 9))

    # -- numbers ---------------------------------------------------------
    def _update_readouts(self, lens, d_o, h_o, info):
        f = lens.f

        def fmt(v, nd=3):
            if v is None or (isinstance(v, float) and not math.isfinite(v)):
                return "inf"
            return ("%." + str(nd) + "f") % v

        x_o = d_o - f
        x_i = info.d_i - f if math.isfinite(info.d_i) else math.inf
        newton = x_o * x_i if math.isfinite(x_i) else math.inf

        vals = {
            "f": fmt(f), "d_o": fmt(d_o), "d_i": fmt(info.d_i),
            "m": fmt(info.m), "h_o": fmt(h_o), "h_i": fmt(info.h_i),
            "x_o": fmt(x_o), "x_i": fmt(x_i),
            "newton": fmt(newton), "fsq": fmt(f * f),
        }
        for key, label in self.out.items():
            label.configure(text=vals.get(key, "--"))

        if info.nature == "at infinity":
            self.lbl_nature.configure(text="no image", foreground=WARN)
            self.lbl_case.configure(text="The object is exactly on the focal "
                                         "point, so the rays leave parallel.")
        else:
            colour = IMAGE_R if info.nature == "real" else IMAGE_V
            self.lbl_nature.configure(
                text="%s, %s, %s" % (info.nature, info.orientation, info.size),
                foreground=colour)
            self.lbl_case.configure(
                text="%s. Caught on a screen: %s. Everyday example: %s."
                     % (info.case.capitalize(),
                        "yes" if info.projectable else "no, the light never "
                                                       "goes there",
                        info.use))

        # Newton's identity, checked live rather than only in the test suite.
        if math.isfinite(newton) and abs(f) > 0.0:
            rel = abs(newton - f * f) / (f * f)
            self.lbl_check.configure(
                text="live check:  x_o x_i / f^2 = %.12f" % (newton / (f * f)),
                foreground=IMAGE_R if rel < 1e-9 else WARN)
        else:
            self.lbl_check.configure(text="live check:  not defined here",
                                     foreground=MUTED)

    def _update_plot(self, lens, d_o, info):
        f = lens.f
        if self._last_f != f:
            self._last_f = f
            self.ax.clear()
            style_axes(self.ax, "Where the image goes",
                       "object distance  $d_o$  (cm)",
                       "image distance  $d_i$  (cm)")
            left = [f * (0.18 + 0.78 * k / 240.0) for k in range(241)]
            right = [f * (1.03 + 5.0 * k / 240.0) for k in range(241)]
            self.ax.plot(left, [op.image_distance(f, d) for d in left],
                         color=IMAGE_V, lw=1.8)
            self.ax.plot(right, [op.image_distance(f, d) for d in right],
                         color=IMAGE_R, lw=1.8)
            self.ax.axvline(f, color=WARN, lw=1.0, ls="--")
            self.ax.axhline(0.0, color=AXIS, lw=1.0)
            self.ax.set_xlim(0.0, 6.0 * abs(f))
            self.ax.set_ylim(-5.0 * abs(f), 5.0 * abs(f))
            self.marker, = self.ax.plot([], [], "o", color=ACCENT, ms=8)

        if math.isfinite(info.d_i) and abs(info.d_i) < 5.0 * abs(f):
            self.marker.set_data([d_o], [info.d_i])
        else:
            self.marker.set_data([], [])
        self.plot_canvas.draw_idle()


# ---------------------------------------------------------------------------
# Screen 3 -- Physics Explanation
# ---------------------------------------------------------------------------
class TheoryScreen(ttk.Frame):
    TEXT = """\
THE VARIABLES

    f       focal length of the lens                      cm
            positive for a converging (convex) lens
            negative for a diverging (concave) lens

    d_o     object distance, measured from the lens       cm
            positive for a real object in front of it

    d_i     image distance, measured from the lens        cm
            positive  -> real image, on the far side
            negative  -> virtual image, on the near side

    h_o     object height                                 cm
    h_i     image height, negative means inverted         cm
    m       magnification, h_i / h_o                      none

    u, u'   ray slope before and after the lens           none
    y       height at which a ray crosses the lens        cm

    n       refractive index of the glass                 none
    R1, R2  radii of the two surfaces                     cm
    t       centre thickness of the glass                 cm

THE SIGN CONVENTION, STATED ONCE

Light runs left to right. The lens sits at the origin. A distance measured
against the light's direction of travel is negative. That one rule produces
every minus sign in the equations, and it is why a real image comes out
inverted while a virtual image does not.

HOW TO READ THE RAY DIAGRAM

    1. The CENTRAL ray crosses the lens at y = 0. Since the lens bends a ray
       by y/f, it is not bent at all, and goes straight through.

    2. The PARALLEL ray arrives with slope zero at height h_o. It leaves with
       slope -h_o/f, which aims it exactly at the back focal point F2.

    3. The FOCAL ray is aimed at the front focal point F1 on its way in. It
       leaves exactly parallel to the axis.

Rays 2 and 3 are mirror images of each other. Both behaviours fall out of the
same bending rule; neither is put in by hand.

WHAT THE SIMULATION IS NOT MODELLING

    .  the lens is treated as thin on Screen 2: light bends once, at a plane
    .  only paraxial rays are exact, so the three construction rays are ideal
    .  one wavelength, so no chromatic aberration
    .  no reflection loss at the surfaces, and no absorption in the glass

Screen 4 drops the first two of these: it traces rays through two real
spherical surfaces with the full Snell's law, and shows exactly how far the
thin-lens answer is from the truth, and where that error comes from.
"""

    def __init__(self, parent):
        super().__init__(parent, style="Root.TFrame")
        wrap = ttk.Frame(self, style="Root.TFrame")
        wrap.pack(fill="both", expand=True, padx=16, pady=12)
        ttk.Label(wrap, text="Physics Explanation",
                  style="H1.TLabel").pack(anchor="w")
        ttk.Label(wrap, text="Screen 3 of 4",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 10))

        body = ttk.Frame(wrap, style="Root.TFrame")
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body, style="Panel.TFrame", padding=6)
        left.pack(side="left", fill="both")
        fig = build_equations_figure(
            Figure(figsize=(5.4, 7.0), dpi=100, facecolor=PANEL))
        canvas = FigureCanvasTkAgg(fig, master=left)
        canvas.get_tk_widget().pack(fill="both", expand=True)
        canvas.draw()

        box = tk.Text(body, wrap="word", font=MONO_SM, bg=PANEL, fg=INK,
                      relief="flat", padx=16, pady=12, highlightthickness=1,
                      highlightbackground=EDGE)
        box.pack(side="left", fill="both", expand=True, padx=(10, 0))
        box.insert("1.0", self.TEXT)
        box.tag_configure("head", foreground=ACCENT,
                          font=(MONOF, 9, "bold"))
        for i, line in enumerate(self.TEXT.split("\n"), start=1):
            s = line.strip()
            if s and s == s.upper() and len(s) > 6:
                box.tag_add("head", f"{i}.0", f"{i}.end")
        box.configure(state="disabled")


# ---------------------------------------------------------------------------
# Screen 4 -- Results and Observations
# ---------------------------------------------------------------------------
class ResultsScreen(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Root.TFrame")
        self.rep = None
        wrap = ttk.Frame(self, style="Root.TFrame")
        wrap.pack(fill="both", expand=True, padx=16, pady=12)

        head = ttk.Frame(wrap, style="Root.TFrame")
        head.pack(fill="x")
        ttk.Label(head, text="Results and Observations",
                  style="H1.TLabel").pack(side="left")
        self.btn = ttk.Button(head, text="Run validation",
                              command=self.run)
        self.btn.pack(side="right")
        ttk.Label(wrap, text="Screen 4 of 4",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 10))

        body = ttk.Frame(wrap, style="Root.TFrame")
        body.pack(fill="both", expand=True)

        self.fig = Figure(figsize=(8.4, 6.0), dpi=100, facecolor=PANEL)
        self.canvas = FigureCanvasTkAgg(self.fig, master=body)
        self.canvas.get_tk_widget().pack(side="left", fill="both", expand=True)

        right = ttk.Frame(body, style="Panel.TFrame", padding=6)
        right.pack(side="left", fill="both", padx=(10, 0))
        self.text = tk.Text(right, wrap="none", font=(MONOF, 8),
                            bg=PANEL, fg=INK, relief="flat", width=62,
                            highlightthickness=0)
        bar = ttk.Scrollbar(right, orient="vertical",
                            command=self.text.yview)
        self.text.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.insert("1.0", "Press 'Run validation' to execute all seven "
                                "tests.\nIt takes well under a second.")
        self.text.configure(state="disabled")

    def run(self):
        self.btn.configure(state="disabled", text="running...")
        self.update_idletasks()
        try:
            rep = validation.full_report()
            body, passed = validation.format_report(rep)
            self.rep = rep
            self.text.configure(state="normal")
            self.text.delete("1.0", "end")
            self.text.insert("1.0", body)
            self.text.configure(state="disabled")
            build_results_figure(self.fig, rep)
            self.canvas.draw()
            self.btn.configure(
                text="All 7 passed" if passed else "Some tests FAILED")
        finally:
            self.btn.configure(state="normal")


# ---------------------------------------------------------------------------
# Application shell
# ---------------------------------------------------------------------------
class OpticsApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Lens Optics -- Ray Tracing Simulation")
        resolve_fonts(self)          # before any widget is built
        self.geometry(fit_to_screen(self))
        self.configure(bg=BG)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Root.TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK)
        style.configure("H1.TLabel", background=BG, foreground=INK,
                        font=(SANS, 17, "bold"))
        style.configure("H3.TLabel", background=PANEL, foreground=ACCENT,
                        font=(SANS, 10, "bold"))
        style.configure("Sub.TLabel", background=BG, foreground=MUTED,
                        font=(SANS, 9))
        style.configure("Param.TLabel", background=PANEL, foreground=MUTED,
                        font=(SANS, 9))
        style.configure("Value.TLabel", background=PANEL, foreground=INK,
                        font=(MONOF, 9, "bold"))
        style.configure("Unit.TLabel", background=PANEL, foreground=MUTED,
                        font=(SANS, 8))
        style.configure("Verdict.TLabel", background=PANEL, foreground=INK,
                        font=(SANS, 11, "bold"))
        style.configure("Note.TLabel", background=PANEL, foreground=MUTED,
                        font=(SANS, 9))
        style.configure("Panel.TRadiobutton", background=PANEL,
                        foreground=INK, font=(SANS, 9))
        style.map("Panel.TRadiobutton", background=[("active", PANEL)])
        style.configure("Panel.TCheckbutton", background=PANEL,
                        foreground=INK, font=(SANS, 9))
        style.map("Panel.TCheckbutton", background=[("active", PANEL)])
        style.configure("TButton", background=EDGE, foreground=INK,
                        font=(SANS, 9), borderwidth=0, padding=5)
        style.map("TButton", background=[("active", ACCENT)],
                  foreground=[("active", BG)])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=PANEL, foreground=MUTED,
                        padding=(16, 8), font=(SANS, 10))
        style.map("TNotebook.Tab", background=[("selected", EDGE)],
                  foreground=[("selected", INK)])
        style.configure("TSeparator", background=EDGE)
        style.configure("Horizontal.TScale", background=PANEL,
                        troughcolor=EDGE, borderwidth=0)
        style.configure("Vertical.TScrollbar", background=EDGE,
                        troughcolor=PANEL, borderwidth=0, arrowcolor=MUTED)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)
        nb.add(IntroScreen(nb), text="1. Introduction")
        nb.add(SimulationScreen(nb), text="2. Main Simulation")
        nb.add(TheoryScreen(nb), text="3. Physics Explanation")
        nb.add(ResultsScreen(nb), text="4. Results and Observations")
        nb.select(1)


if __name__ == "__main__":
    OpticsApp().mainloop()
