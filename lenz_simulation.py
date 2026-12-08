#!/usr/bin/env python3
"""
lenz_simulation.py
==================
Visualizing Physics Through Code:
Interactive Digital Simulation of LENZ'S LAW -- the direction of induced current.

The window is organised as the four screens required by the project
storyboard:

    Screen 1  Introduction
    Screen 2  Main Simulation      (animation + live graphs + controls)
    Screen 3  Physics Explanation  (laws, equations, variables)
    Screen 4  Results and Observations (validation against theory)

All physics comes from `lenz_physics.py`; all testing from
`lenz_validation.py`. This file is presentation only.

Run with:   python3 lenz_simulation.py
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk

import numpy as np
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import lenz_validation as validation
from lenz_figures import (ACCENT, AMBER, BG, COPPER, EDGE, FLUX, GREEN, INK,
                          MUTED, NORTH, PANEL, SOUTH, build_equations_figure,
                          build_results_figure, style_axes)
from lenz_physics import (MODE_COASTING, MODE_DRIVEN, CoilMagnet, Run,
                          induced_current_description)

# ---------------------------------------------------------------------------
# Appearance (palette and figure building are shared with lenz_figures.py)
# ---------------------------------------------------------------------------
FRAME_MS   = 30         # animation frame period, ms
MAGNET_LEN = 0.030      # drawn length of the bar magnet, m
FIELD_LINES = (0.013, 0.024, 0.038)   # dipole field-line sizes r0, m
START_RADII = 6.0       # magnet starts this many coil radii from the centre
CANVAS_W   = 830
CANVAS_H   = 330
MONO       = ("DejaVu Sans Mono", 10)
MONO_SM    = ("DejaVu Sans Mono", 9)


# ---------------------------------------------------------------------------
# A labelled slider that reports its value
# ---------------------------------------------------------------------------
class ParamSlider(ttk.Frame):
    """One physical parameter: name, slider, live value, unit."""

    def __init__(self, parent, text, lo, hi, init, unit="",
                 fmt="{:.3f}", integer=False, command=None):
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
        self.readout.configure(text=f"{self.fmt.format(self.value)} {self.unit}".strip())

    def _changed(self, _evt=None):
        self._refresh()
        if self._command:
            self._command()


# ---------------------------------------------------------------------------
# Screen 1 -- Introduction
# ---------------------------------------------------------------------------
class IntroScreen(ttk.Frame):
    TEXT = """\
SELECTED PHYSICS CONCEPT
    Lenz's Law -- the direction of an induced current.

THE PHENOMENON
    When a bar magnet moves along the axis of a coil of wire, the magnetic
    flux threading the coil changes. Faraday's law says that a changing flux
    induces an electromotive force (emf) in the coil. Lenz's law is the part
    that fixes the DIRECTION of the resulting current:

        The induced current always flows in the direction that OPPOSES
        the change in magnetic flux that produced it.

    Pushing a magnet towards the coil makes the near face of the coil become
    the same magnetic pole as the approaching pole, so the coil pushes back.
    Pulling the magnet away makes the near face become the opposite pole, so
    the coil pulls it back. Either way, the coil resists what you are doing.
    That resistance is why the minus sign in Faraday's law exists, and it is
    the reason electrical generators require mechanical work to turn.

WHY THIS IS HARD TO SEE IN A LECTURE
    The flux, the emf, the current direction and the reaction force all change
    together, continuously, and in a few hundredths of a second. A static
    textbook figure can only show one instant. This simulation plays the event
    in slow motion while displaying every quantity at once, and lets you
    reverse the magnet's poles or its direction of travel to see the induced
    current reverse with it.

REAL-WORLD APPLICATIONS
    * Electrical generators and alternators
    * Induction cooktops and induction furnaces
    * Regenerative braking in electric vehicles and trains
    * Eddy-current brakes on roller coasters and industrial saws
    * Metal detectors, transformers, induction charging pads

HOW TO USE THIS PROGRAM
    Screen 2  Main Simulation
        Press Start. Watch the magnet cross the coil while the flux and emf
        graphs are drawn live. Then change a control and run it again.
        The controls that demonstrate Lenz's law most directly are
        "Magnet orientation" and "Direction of travel": either one reverses
        the induced current, and reversing both restores it.

    Screen 3  Physics Explanation
        The laws, the equations actually coded, and what every symbol means.

    Screen 4  Results and Observations
        Press "Run validation". The program tests its own physics against
        closed-form theory and reports the numerical agreement.
"""

    def __init__(self, parent):
        super().__init__(parent, style="App.TFrame", padding=(26, 20))

        ttk.Label(self, text="Visualizing Physics Through Code",
                  style="Kicker.TLabel").pack(anchor="w")
        ttk.Label(self, text="Lenz's Law: The Direction of Induced Current",
                  style="Title.TLabel").pack(anchor="w", pady=(2, 2))
        ttk.Label(self,
                  text="Interactive Digital Simulation  |  "
                       "Physics 102L Performance Assessment Task  |  "
                       "Role: Multimedia Developer",
                  style="Sub.TLabel").pack(anchor="w", pady=(0, 14))

        box = tk.Text(self, wrap="word", bg=PANEL, fg=INK, bd=0,
                      font=MONO, padx=18, pady=14, relief="flat",
                      insertwidth=0, highlightthickness=1,
                      highlightbackground=EDGE, highlightcolor=EDGE)
        box.pack(fill="both", expand=True)
        box.insert("1.0", self.TEXT)

        for tag, color, weight in (("head", ACCENT, "bold"),
                                   ("rule", GREEN, "bold")):
            box.tag_configure(tag, foreground=color,
                              font=("DejaVu Sans Mono", 10, weight))
        # highlight the all-caps section headings and the statement of the law
        for i, line in enumerate(self.TEXT.splitlines(), start=1):
            if line and not line.startswith(" ") and line == line.upper():
                box.tag_add("head", f"{i}.0", f"{i}.end")
            if "OPPOSES" in line or "the change in magnetic flux" in line:
                box.tag_add("rule", f"{i}.0", f"{i}.end")
        box.configure(state="disabled")


# ---------------------------------------------------------------------------
# Screen 2 -- Main Simulation
# ---------------------------------------------------------------------------
class SimulationScreen(ttk.Frame):

    READOUTS = [
        ("t",        "time t",                 "s"),
        ("z",        "magnet position z",      "cm"),
        ("v",        "magnet velocity v",      "m/s"),
        ("flux",     "flux / turn  Phi",       "uWb"),
        ("linkage",  "flux linkage  N*Phi",    "mWb"),
        ("dldt",     "rate of change dl/dt",   "V"),
        ("emf",      "induced emf  e",         "mV"),
        ("current",  "induced current I",      "mA"),
        ("force",    "force on magnet F",      "mN"),
        ("power",    "power dissipated P",     "mW"),
        ("heat",     "energy dissipated",      "mJ"),
        ("ke",       "kinetic energy",         "mJ"),
    ]

    def __init__(self, parent):
        super().__init__(parent, style="App.TFrame", padding=(12, 10))

        self.model = CoilMagnet()
        self.playing = False
        self.finished = False
        self.travel = 1          # +1 = left to right, -1 = right to left
        self.orientation = 1     # +1 = north pole leading, -1 = south leading
        self._frame_count = 0
        self._series = {"t": [], "linkage": [], "emf": []}

        left = ttk.Frame(self, style="App.TFrame")
        left.grid(row=0, column=0, sticky="nsew")
        right = ttk.Frame(self, style="App.TFrame")
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_canvas(left)
        self._build_plots(left)
        self._build_controls(right)
        self._build_readouts(right)

        self._new_pass()
        self.after(FRAME_MS, self._tick)

    # -- construction --------------------------------------------------------
    def _build_canvas(self, parent):
        wrap = ttk.Labelframe(parent, text=" Animation ", style="Card.TLabelframe")
        wrap.pack(fill="x")
        self.canvas = tk.Canvas(wrap, width=CANVAS_W, height=CANVAS_H,
                                bg=PANEL, highlightthickness=0)
        self.canvas.pack(padx=6, pady=6)

    def _build_plots(self, parent):
        wrap = ttk.Labelframe(parent, text=" Live graphs ", style="Card.TLabelframe")
        wrap.pack(fill="both", expand=True, pady=(8, 0))

        self.fig = Figure(figsize=(8.3, 2.9), dpi=100, facecolor=PANEL)
        self.fig.subplots_adjust(left=0.085, right=0.985, top=0.96,
                                 bottom=0.14, hspace=0.12)
        self.ax_flux = self.fig.add_subplot(211)
        self.ax_emf = self.fig.add_subplot(212, sharex=self.ax_flux)

        style_axes(self.ax_flux, ylabel=r"flux linkage  $N\Phi$  (mWb)",
                   ylabel_color=FLUX)
        style_axes(self.ax_emf, xlabel="time (s)",
                   ylabel=r"induced emf  $\varepsilon$  (mV)",
                   ylabel_color=ACCENT)
        self.ax_flux.tick_params(labelbottom=False)
        self.ax_emf.axhline(0.0, color=MUTED, lw=0.9, ls="--")

        (self.line_flux,) = self.ax_flux.plot([], [], color=FLUX, lw=1.9)
        (self.line_emf,) = self.ax_emf.plot([], [], color=ACCENT, lw=1.9)
        self.dot_flux = self.ax_flux.plot([], [], "o", color=FLUX, ms=5)[0]
        self.dot_emf = self.ax_emf.plot([], [], "o", color=ACCENT, ms=5)[0]

        self.plot_canvas = FigureCanvasTkAgg(self.fig, master=wrap)
        self.plot_canvas.get_tk_widget().pack(fill="both", expand=True,
                                             padx=6, pady=6)

    def _build_controls(self, parent):
        # ---- scenario ------------------------------------------------------
        sc = ttk.Labelframe(parent, text=" Scenario ", style="Card.TLabelframe")
        sc.pack(fill="x")
        inner = ttk.Frame(sc, style="Panel.TFrame", padding=(10, 6))
        inner.pack(fill="x")

        self.mode_var = tk.StringVar(value=MODE_DRIVEN)
        ttk.Label(inner, text="Motion", style="Param.TLabel").pack(anchor="w")
        for label, val in (("Driven at constant speed", MODE_DRIVEN),
                           ("Coasting -- magnetic braking", MODE_COASTING)):
            ttk.Radiobutton(inner, text=label, value=val,
                            variable=self.mode_var,
                            command=self._scenario_changed,
                            style="Panel.TRadiobutton").pack(anchor="w")

        ttk.Label(inner, text="Direction of travel",
                  style="Param.TLabel").pack(anchor="w", pady=(8, 0))
        self.travel_var = tk.IntVar(value=1)
        for label, val in (("Left  ->  Right", 1), ("Right  ->  Left", -1)):
            ttk.Radiobutton(inner, text=label, value=val,
                            variable=self.travel_var,
                            command=self._scenario_changed,
                            style="Panel.TRadiobutton").pack(anchor="w")

        ttk.Label(inner, text="Magnet orientation",
                  style="Param.TLabel").pack(anchor="w", pady=(8, 0))
        self.orient_var = tk.IntVar(value=1)
        for label, val in (("North pole leading", 1), ("South pole leading", -1)):
            ttk.Radiobutton(inner, text=label, value=val,
                            variable=self.orient_var,
                            command=self._scenario_changed,
                            style="Panel.TRadiobutton").pack(anchor="w")

        # ---- parameters ----------------------------------------------------
        pf = ttk.Labelframe(parent, text=" Physical parameters ",
                            style="Card.TLabelframe")
        pf.pack(fill="x", pady=(8, 0))
        pbox = ttk.Frame(pf, style="Panel.TFrame", padding=(10, 6))
        pbox.pack(fill="x")

        self.s_speed = ParamSlider(pbox, "magnet speed  |v|", 0.10, 3.00, 1.00,
                                   "m/s", "{:.2f}", command=self._speed_changed)
        self.s_mu = ParamSlider(pbox, "magnet strength  mu", 0.05, 2.00, 0.50,
                                "A.m^2", "{:.2f}", command=self._param_changed)
        self.s_turns = ParamSlider(pbox, "coil turns  N", 10, 1000, 200,
                                   "turns", "{:d}", integer=True,
                                   command=self._param_changed)
        self.s_res = ParamSlider(pbox, "resistance  R", 0.5, 100.0, 10.0,
                                 "ohm", "{:.1f}", command=self._param_changed)
        self.s_radius = ParamSlider(pbox, "coil radius  a", 0.010, 0.045, 0.020,
                                    "m", "{:.3f}", command=self._param_changed)
        self.s_mass = ParamSlider(pbox, "magnet mass", 0.005, 0.100, 0.020,
                                  "kg", "{:.3f}", command=self._param_changed)
        for s in (self.s_speed, self.s_mu, self.s_turns, self.s_res,
                  self.s_radius, self.s_mass):
            s.pack(fill="x")

        # ---- playback ------------------------------------------------------
        pb = ttk.Labelframe(parent, text=" Playback ", style="Card.TLabelframe")
        pb.pack(fill="x", pady=(8, 0))
        pbx = ttk.Frame(pb, style="Panel.TFrame", padding=(10, 6))
        pbx.pack(fill="x")

        self.s_slowmo = ParamSlider(pbx, "slow motion  (1 s shown per)",
                                    5.0, 200.0, 50.0, "x", "{:.0f}")
        self.s_slowmo.pack(fill="x")

        btns = ttk.Frame(pbx, style="Panel.TFrame")
        btns.pack(fill="x", pady=(4, 2))
        self.btn_play = ttk.Button(btns, text="Start", width=9,
                                   command=self._toggle_play)
        self.btn_play.pack(side="left")
        ttk.Button(btns, text="Reset", width=8,
                   command=self._new_pass).pack(side="left", padx=5)
        self.loop_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(btns, text="loop", variable=self.loop_var,
                        style="Panel.TCheckbutton").pack(side="left", padx=4)

    def _build_readouts(self, parent):
        rf = ttk.Labelframe(parent, text=" Measured values ",
                            style="Card.TLabelframe")
        rf.pack(fill="both", expand=True, pady=(8, 0))
        grid = ttk.Frame(rf, style="Panel.TFrame", padding=(10, 6))
        grid.pack(fill="both", expand=True)

        self.out = {}
        for r, (key, label, unit) in enumerate(self.READOUTS):
            ttk.Label(grid, text=label, style="Read.TLabel").grid(
                row=r, column=0, sticky="w")
            val = ttk.Label(grid, text="--", style="ReadVal.TLabel")
            val.grid(row=r, column=1, sticky="e", padx=(10, 4))
            ttk.Label(grid, text=unit, style="Unit.TLabel").grid(
                row=r, column=2, sticky="w")
            self.out[key] = val
        grid.columnconfigure(1, weight=1)

        self.status = ttk.Label(grid, text="", style="Status.TLabel",
                                wraplength=300, justify="left")
        self.status.grid(row=len(self.READOUTS), column=0, columnspan=3,
                         sticky="we", pady=(10, 0))

    # -- model / scenario wiring --------------------------------------------
    def _signed_mu(self):
        """Dipole moment along +z: flips with orientation AND with travel."""
        return self.s_mu.value * self.orient_var.get() * self.travel_var.get()

    def _sync_model(self):
        m = self.model
        m.mu = self._signed_mu()
        m.N = self.s_turns.value
        m.R = self.s_res.value
        m.a = self.s_radius.value
        m.mass = self.s_mass.value

    def _new_pass(self):
        """Place the magnet back at the start and clear the graphs."""
        self.travel = self.travel_var.get()
        self.orientation = self.orient_var.get()
        self._sync_model()

        z0 = -self.travel * START_RADII * self.model.a
        v0 = self.travel * self.s_speed.value
        self.run = Run(self.model, mode=self.mode_var.get(), v0=v0, z0=z0)
        self.finished = False
        self._series = {"t": [], "linkage": [], "emf": []}
        self._redraw_plots(force=True)
        self._draw_scene()
        self._update_readouts()

    def _scenario_changed(self):
        was = self.playing
        self._new_pass()
        self.playing = was
        self.btn_play.configure(text="Pause" if self.playing else "Start")

    def _param_changed(self):
        self._sync_model()
        if not self.playing:
            self._draw_scene()
            self._update_readouts()

    def _speed_changed(self):
        if self.mode_var.get() == MODE_DRIVEN:
            # take effect immediately -- this is the headline interaction
            self.run.v = self.travel * self.s_speed.value
            if not self.playing:
                self._draw_scene()
                self._update_readouts()
        else:
            self._scenario_changed()

    def _toggle_play(self):
        if self.finished:
            self._new_pass()
        self.playing = not self.playing
        self.btn_play.configure(text="Pause" if self.playing else "Start")

    # -- animation loop ------------------------------------------------------
    def _tick(self):
        if self.playing and not self.finished:
            self._advance()
            self._draw_scene()
            self._update_readouts()
            self._frame_count += 1
            if self._frame_count % 2 == 0:
                self._redraw_plots()
        self.after(FRAME_MS, self._tick)

    def _advance(self):
        """Advance the physics by one display frame, in slow motion."""
        slow = max(1.0, self.s_slowmo.value)
        sim_span = (FRAME_MS / 1000.0) / slow        # simulated seconds / frame
        a = self.model.a
        speed = max(abs(self.run.v), 1e-6)

        # keep the spatial step well below the coil radius for accuracy
        n_sub = int(math.ceil(speed * sim_span / (a / 300.0)))
        n_sub = min(max(n_sub, 1), 400)
        dt = sim_span / n_sub

        for _ in range(n_sub):
            self.run.step(dt)
            r = self.run.readings()
            self._series["t"].append(r["t"])
            self._series["linkage"].append(r["linkage"])
            self._series["emf"].append(r["emf"])

        # end-of-pass detection
        past_end = self.run.z * self.travel > START_RADII * a
        stalled = (self.mode_var.get() == MODE_COASTING
                   and abs(self.run.v) < 0.02 * max(self.s_speed.value, 1e-9))
        if past_end or stalled:
            if self.loop_var.get():
                self._new_pass()
            else:
                self.finished = True
                self.playing = False
                self.btn_play.configure(text="Start")

    # -- drawing -------------------------------------------------------------
    def _geometry(self):
        """
        Pixels per metre.

        Chosen as the largest scale that simultaneously keeps three things on
        the canvas for every coil radius the slider allows:
          * the magnet at its start position, 6 coil radii out,
          * the full height of the coil,
          * the outermost drawn field line.
        """
        a = self.model.a
        z_span = START_RADII * a + MAGNET_LEN / 2 + 0.004
        ppm = min((CANVAS_W / 2 - 28) / z_span,
                  (CANVAS_H / 2 - 44) / a,
                  (CANVAS_H / 2 - 18) / max(FIELD_LINES))
        return ppm, CANVAS_W / 2.0, CANVAS_H / 2.0

    def _draw_scene(self):
        c = self.canvas
        c.delete("all")
        ppm, cx, cy = self._geometry()
        m = self.model
        r = self.run.readings()

        lenz = induced_current_description(m, self.run.z, self.run.v)
        a_px = m.a * ppm
        zm_px = cx + self.run.z * ppm

        # --- axis ----------------------------------------------------------
        c.create_line(10, cy, CANVAS_W - 10, cy, fill=EDGE, dash=(5, 5))
        c.create_text(CANVAS_W - 14, cy - 11, text="+z", fill=MUTED,
                      anchor="e", font=MONO_SM)

        self._draw_flux_arrows(c, cx, cy, a_px, r)
        self._draw_coil(c, cx, cy, a_px, r, lenz)
        self._draw_field_lines(c, zm_px, cy, ppm)
        self._draw_magnet(c, zm_px, cy, ppm, r)
        self._draw_vectors(c, zm_px, cy, r)
        self._draw_legend(c, r, lenz)

    def _draw_flux_arrows(self, c, cx, cy, a_px, r):
        """Arrows through the coil whose length shows the flux magnitude."""
        peak = self.model.flux_linkage(0.0)
        frac = abs(r["linkage"]) / float(peak) if peak else 0.0
        length = 14 + 52 * min(frac, 1.0)
        direction = 1 if r["linkage"] >= 0 else -1
        for dy in (-0.55, 0.0, 0.55):
            y = cy + dy * a_px
            c.create_line(cx - direction * length / 2, y,
                          cx + direction * length / 2, y,
                          fill=FLUX, width=2, arrow="last",
                          arrowshape=(8, 10, 4))

    def _draw_coil(self, c, cx, cy, a_px, r, lenz):
        """Coil seen edge-on, with the induced current direction marked."""
        half_w = 11
        c.create_oval(cx - half_w, cy - a_px, cx + half_w, cy + a_px,
                      outline=COPPER, width=3)
        c.create_text(cx, cy + a_px + 26,
                      text=f"coil: N = {self.model.N} turns,  "
                           f"a = {self.model.a*100:.1f} cm,  "
                           f"R = {self.model.R:.1f} ohm",
                      fill=MUTED, font=MONO_SM)

        if lenz["interaction"] == "none":
            for y in (cy - a_px, cy + a_px):
                c.create_oval(cx - 10, y - 10, cx + 10, y + 10,
                              outline=MUTED, width=2)
            c.create_text(cx, cy - a_px - 30, text="no induced current",
                          fill=MUTED, font=MONO_SM)
            return

        # current direction and face polarity both come from lenz_physics
        top_into_page = lenz["top_into_page"]
        self._current_symbol(c, cx, cy - a_px, into=top_into_page)
        self._current_symbol(c, cx, cy + a_px, into=not top_into_page)

        left_pole = lenz["left_face_pole"]
        right_pole = lenz["right_face_pole"]
        c.create_text(cx - half_w - 16, cy, text=left_pole, anchor="e",
                      fill=NORTH if left_pole == "N" else SOUTH,
                      font=("DejaVu Sans Mono", 13, "bold"))
        c.create_text(cx + half_w + 16, cy, text=right_pole, anchor="w",
                      fill=NORTH if right_pole == "N" else SOUTH,
                      font=("DejaVu Sans Mono", 13, "bold"))

        c.create_text(cx, cy - a_px - 30,
                      text=f"induced I = {r['current']*1e3:+.3f} mA   "
                           f"(top of coil: {'into' if top_into_page else 'out of'} page)",
                      fill=ACCENT, font=MONO_SM)

    @staticmethod
    def _current_symbol(c, x, y, into: bool, rad=11):
        """Draw a font-independent into-page (x) or out-of-page (dot) marker."""
        c.create_oval(x - rad, y - rad, x + rad, y + rad,
                      outline=ACCENT, fill=PANEL, width=2)
        if into:
            d = rad * 0.52
            c.create_line(x - d, y - d, x + d, y + d, fill=ACCENT, width=2)
            c.create_line(x - d, y + d, x + d, y - d, fill=ACCENT, width=2)
        else:
            d = rad * 0.3
            c.create_oval(x - d, y - d, x + d, y + d, fill=ACCENT, outline=ACCENT)

    def _draw_field_lines(self, c, zm_px, cy, ppm):
        """Dipole field lines r = r0 sin^2(theta), both hemispheres."""
        sign = 1 if self.model.mu >= 0 else -1
        theta = np.linspace(0.14, math.pi - 0.14, 70)
        s2, cth, sth = np.sin(theta) ** 2, np.cos(theta), np.sin(theta)

        for r0 in FIELD_LINES:
            rr = r0 * s2
            zz = sign * rr * cth * ppm
            yy = rr * sth * ppm
            for mirror in (1, -1):
                pts = []
                for dz, dy in zip(zz, mirror * yy):
                    pts.extend((zm_px + dz, cy + dy))
                c.create_line(*pts, fill="#49556b", width=1, smooth=True)

            # one arrowhead per line showing the field direction (N -> S)
            k = len(theta) // 2
            x0, y0 = zm_px + zz[k], cy + yy[k]
            c.create_line(x0 + sign * 9, y0, x0 - sign * 9, y0,
                          fill="#5f6d86", width=1, arrow="last",
                          arrowshape=(7, 8, 3))

    def _draw_magnet(self, c, zm_px, cy, ppm, r):
        half = MAGNET_LEN / 2 * ppm
        h = 15
        north_on_right = self.model.mu >= 0
        right_col, left_col = ((NORTH, SOUTH) if north_on_right
                               else (SOUTH, NORTH))
        right_lbl, left_lbl = (("N", "S") if north_on_right else ("S", "N"))

        c.create_rectangle(zm_px - half, cy - h, zm_px, cy + h,
                           fill=left_col, outline="")
        c.create_rectangle(zm_px, cy - h, zm_px + half, cy + h,
                           fill=right_col, outline="")
        c.create_rectangle(zm_px - half, cy - h, zm_px + half, cy + h,
                           outline=INK, width=1)
        c.create_text(zm_px - half / 2, cy, text=left_lbl, fill="white",
                      font=("DejaVu Sans Mono", 12, "bold"))
        c.create_text(zm_px + half / 2, cy, text=right_lbl, fill="white",
                      font=("DejaVu Sans Mono", 12, "bold"))

    def _draw_vectors(self, c, zm_px, cy, r):
        """Velocity (green, above) and magnetic force (amber, below)."""
        v, f = r["v"], r["force"]
        if abs(v) > 1e-9:
            L = 26 + 34 * min(abs(v) / 3.0, 1.0)
            y = cy - 38
            c.create_line(zm_px, y, zm_px + math.copysign(L, v), y,
                          fill=GREEN, width=3, arrow="last",
                          arrowshape=(10, 12, 5))
            c.create_text(zm_px + math.copysign(L + 8, v), y,
                          text=f"v = {v:+.2f} m/s", fill=GREEN,
                          anchor="w" if v > 0 else "e", font=MONO_SM)

        if abs(f) > 1e-12:
            fmax = 1e-3
            L = 22 + 38 * min(abs(f) / fmax, 1.0)
            y = cy + 38
            c.create_line(zm_px, y, zm_px + math.copysign(L, f), y,
                          fill=AMBER, width=3, arrow="last",
                          arrowshape=(10, 12, 5))
            c.create_text(zm_px + math.copysign(L + 8, f), y,
                          text=f"F = {f*1e3:+.3f} mN", fill=AMBER,
                          anchor="w" if f > 0 else "e", font=MONO_SM)

    def _draw_legend(self, c, r, lenz):
        if lenz["interaction"] == "none":
            msg = ("Flux through the coil is momentarily stationary, so there "
                   "is no induced emf and no current.")
        else:
            msg = (f"Magnet {lenz['motion'].upper()}  |  flux magnitude "
                   f"{lenz['flux_trend']}  |  near face of coil becomes "
                   f"{lenz['near_face_pole']}, facing the magnet's "
                   f"{lenz['magnet_facing_pole']} pole  ->  the coil "
                   f"{lenz['interaction'].upper()} the magnet, opposing its motion.")
        c.create_text(14, 16, text=msg, fill=INK, anchor="nw",
                      font=MONO_SM, width=CANVAS_W - 28)
        c.create_text(14, CANVAS_H - 14,
                      text="purple = flux through coil    grey = magnet's field    "
                           "green = velocity    amber = force on magnet",
                      fill=MUTED, anchor="sw", font=("DejaVu Sans Mono", 8))

    # -- numbers and graphs --------------------------------------------------
    def _update_readouts(self):
        r = self.run.readings()
        vals = {
            "t": f"{r['t']:.4f}",
            "z": f"{r['z']*100:+.2f}",
            "v": f"{r['v']:+.3f}",
            "flux": f"{r['flux']*1e6:+.3f}",
            "linkage": f"{r['linkage']*1e3:+.4f}",
            "dldt": f"{r['dlinkage_dt']:+.5f}",
            "emf": f"{r['emf']*1e3:+.4f}",
            "current": f"{r['current']*1e3:+.4f}",
            "force": f"{r['force']*1e3:+.5f}",
            "power": f"{r['power']*1e3:.5f}",
            "heat": f"{r['heat']*1e3:.5f}",
            "ke": f"{r['ke']*1e3:.4f}",
        }
        for k, text in vals.items():
            self.out[k].configure(text=text)

        pred = self.model.emf_peak(self.s_speed.value)
        self.status.configure(
            text=(f"Predicted peak |emf| = {pred*1e3:.3f} mV at "
                  f"z = +/- {self.model.a/2*100:.2f} cm   (eq. 9)\n"
                  f"emf = -d(N*Phi)/dt  ->  the emf trace is the negative "
                  f"slope of the flux trace."))

    def _redraw_plots(self, force=False):
        t = self._series["t"]
        if not t:
            for ln in (self.line_flux, self.line_emf, self.dot_flux, self.dot_emf):
                ln.set_data([], [])
            self.ax_flux.set_xlim(0, 0.3)
            self.plot_canvas.draw_idle()
            return

        lam = [x * 1e3 for x in self._series["linkage"]]
        emf = [x * 1e3 for x in self._series["emf"]]

        self.line_flux.set_data(t, lam)
        self.line_emf.set_data(t, emf)
        self.dot_flux.set_data([t[-1]], [lam[-1]])
        self.dot_emf.set_data([t[-1]], [emf[-1]])

        self.ax_flux.set_xlim(0, max(t[-1] * 1.02, 1e-3))
        for ax, data in ((self.ax_flux, lam), (self.ax_emf, emf)):
            lo, hi = min(data), max(data)
            pad = max((hi - lo) * 0.15, abs(hi) * 0.15, 1e-6)
            ax.set_ylim(lo - pad, hi + pad)
        self.plot_canvas.draw_idle()


# ---------------------------------------------------------------------------
# Screen 3 -- Physics Explanation
# ---------------------------------------------------------------------------
class TheoryScreen(ttk.Frame):

    TEXT = """\
VARIABLES AND CONSTANTS
    mu0  permeability of free space   4*pi x 10^-7 T.m/A   (constant)
    mu   magnet dipole moment         A.m^2    how strong the magnet is
    N    number of coil turns         -        each turn links the same flux
    a    coil radius                  m        sets the coupling length scale
    R    total circuit resistance     ohm      coil + external load
    z    magnet position from centre  m        z<0 approaching, z>0 receding
    v    magnet velocity  dz/dt       m/s      the user-controlled variable
    Phi  flux through one turn        Wb       = T.m^2
    lam  flux linkage  N*Phi          Wb
    eps  induced emf                  V
    I    induced current              A        its SIGN is the Lenz result
    F    force on the magnet          N
    P    power dissipated             W

WHERE THE EQUATIONS COME FROM
    Equation (1) is exact for a point dipole on the axis of a circular loop.
    It follows from reciprocity: the flux the magnet sends through the loop
    equals mu times the on-axis field the loop would produce per unit current,
    mu0*a^2 / 2(a^2+z^2)^(3/2). Treating the bar magnet as a point dipole is
    the single approximation in this model.

    Equation (4) is the whole simulation in one line. Because K(z) is known
    analytically, dPhi/dt never has to be estimated numerically -- the program
    computes the exact derivative and multiplies by v.

HOW LENZ'S LAW APPEARS IN THE RESULTS
    1. K(z) is largest at z = 0, so lambda peaks at the coil centre and
       K'(0) = 0. The emf is therefore exactly ZERO at the centre -- the
       instant the magnet is deepest inside the coil, no current flows.

    2. K'(z) changes sign at z = 0. So the emf, and with it the induced
       current, REVERSES as the magnet passes through. The coil first opposes
       the magnet's arrival, then opposes its departure.

    3. Equation (7) contains mu^2 and K'(z)^2, both positive, multiplied by
       -v. The force is therefore anti-parallel to the velocity for every
       position, every magnet orientation and every direction of travel. This
       is Lenz's law stated as a mechanical fact: the coil always brakes.

    4. Reversing the magnet's poles changes the sign of mu, which reverses
       eps and I -- but NOT F, because F depends on mu^2. Flipping the magnet
       reverses the current and leaves the braking unchanged. Screen 2 lets
       you verify both halves of that statement.

    5. Equation (8) says the mechanical work done against F is exactly the
       electrical energy dissipated in R. If the induced current flowed the
       other way the force would push the magnet along, the magnet would
       speed up, and energy would be created from nothing. Lenz's law is
       energy conservation applied to induction.
"""

    def __init__(self, parent):
        super().__init__(parent, style="App.TFrame", padding=(12, 10))

        ttk.Label(self, text="Physics Explanation", style="Head.TLabel").pack(anchor="w")
        body = ttk.Frame(self, style="App.TFrame")
        body.pack(fill="both", expand=True, pady=(8, 0))

        # --- equations rendered with matplotlib mathtext --------------------
        card = ttk.Labelframe(body, text=" Equations implemented in the code ",
                              style="Card.TLabelframe")
        card.pack(side="left", fill="both", expand=False)

        fig = build_equations_figure(
            Figure(figsize=(5.7, 6.7), dpi=100, facecolor=PANEL))
        canvas = FigureCanvasTkAgg(fig, master=card)
        canvas.get_tk_widget().pack(padx=6, pady=6)
        canvas.draw()

        # --- prose ----------------------------------------------------------
        right = ttk.Labelframe(body, text=" Variables and interpretation ",
                               style="Card.TLabelframe")
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))

        wrap = ttk.Frame(right, style="Panel.TFrame")
        wrap.pack(fill="both", expand=True, padx=6, pady=6)
        bar = ttk.Scrollbar(wrap, orient="vertical")
        box = tk.Text(wrap, wrap="word", bg=PANEL, fg=INK, bd=0, font=MONO_SM,
                      padx=12, pady=10, relief="flat", insertwidth=0,
                      highlightthickness=0, yscrollcommand=bar.set)
        bar.configure(command=box.yview)
        bar.pack(side="right", fill="y")
        box.pack(side="left", fill="both", expand=True)

        box.insert("1.0", self.TEXT)
        box.tag_configure("head", foreground=ACCENT,
                          font=("DejaVu Sans Mono", 9, "bold"))
        for i, line in enumerate(self.TEXT.splitlines(), start=1):
            if line and not line.startswith(" ") and line == line.upper():
                box.tag_add("head", f"{i}.0", f"{i}.end")
        box.configure(state="disabled")


# ---------------------------------------------------------------------------
# Screen 4 -- Results and Observations
# ---------------------------------------------------------------------------
class ResultsScreen(ttk.Frame):

    def __init__(self, parent):
        super().__init__(parent, style="App.TFrame", padding=(12, 10))
        self._done = False

        top = ttk.Frame(self, style="App.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Results and Observations",
                  style="Head.TLabel").pack(side="left")
        self.btn = ttk.Button(top, text="Run validation  (~4 s)",
                              command=self._run)
        self.btn.pack(side="right")
        self.note = ttk.Label(top, text="Not run yet.", style="Sub.TLabel")
        self.note.pack(side="right", padx=12)

        body = ttk.Frame(self, style="App.TFrame")
        body.pack(fill="both", expand=True, pady=(8, 0))

        figcard = ttk.Labelframe(body, text=" Simulation vs theory ",
                                 style="Card.TLabelframe")
        figcard.pack(side="left", fill="both", expand=True)
        self.fig = Figure(figsize=(7.4, 6.4), dpi=100, facecolor=PANEL)
        self.canvas = FigureCanvasTkAgg(self.fig, master=figcard)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)
        self._placeholder()

        txtcard = ttk.Labelframe(body, text=" Validation report ",
                                 style="Card.TLabelframe")
        txtcard.pack(side="left", fill="both", expand=True, padx=(10, 0))
        wrap = ttk.Frame(txtcard, style="Panel.TFrame")
        wrap.pack(fill="both", expand=True, padx=6, pady=6)
        bar = ttk.Scrollbar(wrap, orient="vertical")
        self.box = tk.Text(wrap, wrap="none", bg=PANEL, fg=INK, bd=0,
                           font=("DejaVu Sans Mono", 8), padx=10, pady=8,
                           relief="flat", insertwidth=0, highlightthickness=0,
                           yscrollcommand=bar.set)
        bar.configure(command=self.box.yview)
        bar.pack(side="right", fill="y")
        self.box.pack(side="left", fill="both", expand=True)
        self.box.insert("1.0",
                        "Press \"Run validation\" to test the simulation's\n"
                        "physics against the closed-form predictions.\n\n"
                        "The same tests can be run from a terminal with:\n"
                        "    python3 lenz_validation.py\n")
        self.box.configure(state="disabled")

    def _placeholder(self):
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        ax.set_facecolor(PANEL)
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(EDGE)
        ax.text(0.5, 0.5, "Press  \"Run validation\"", color=MUTED,
                ha="center", va="center", fontsize=13)
        self.canvas.draw()

    def _run(self):
        if self._done:
            return
        self.btn.configure(state="disabled")
        self.note.configure(text="Running tests, please wait...")
        self.update_idletasks()

        rep = validation.full_report()
        text, ok = validation.format_report(rep)

        self._draw(rep)
        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        self.box.insert("1.0", text)
        self.box.configure(state="disabled")
        self.note.configure(
            text="ALL TESTS PASSED" if ok else "SOME TESTS FAILED")
        self.btn.configure(text="Validation complete")
        self._done = True

    def _draw(self, rep):
        build_results_figure(self.fig, rep)
        self.canvas.draw()


# ---------------------------------------------------------------------------
# Application shell
# ---------------------------------------------------------------------------
class LenzApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Lenz's Law -- Interactive Simulation")
        self.configure(bg=BG)
        self.geometry("1280x840")
        self.minsize(1150, 740)
        self._init_style()

        nb = ttk.Notebook(self, style="App.TNotebook")
        nb.pack(fill="both", expand=True, padx=10, pady=10)
        nb.add(IntroScreen(nb), text="  1. Introduction  ")
        nb.add(SimulationScreen(nb), text="  2. Main Simulation  ")
        nb.add(TheoryScreen(nb), text="  3. Physics Explanation  ")
        nb.add(ResultsScreen(nb), text="  4. Results and Observations  ")
        nb.select(1)

    def _init_style(self):
        st = ttk.Style(self)
        st.theme_use("clam")

        st.configure("App.TFrame", background=BG)
        st.configure("Panel.TFrame", background=PANEL)

        st.configure("App.TNotebook", background=BG, borderwidth=0,
                     tabmargins=(2, 4, 2, 0))
        st.configure("App.TNotebook.Tab", background="#161c25",
                     foreground=MUTED, padding=(14, 8), borderwidth=0,
                     font=("DejaVu Sans", 10))
        st.map("App.TNotebook.Tab",
               background=[("selected", PANEL)],
               foreground=[("selected", ACCENT)])

        st.configure("Card.TLabelframe", background=PANEL,
                     bordercolor=EDGE, borderwidth=1, relief="solid")
        st.configure("Card.TLabelframe.Label", background=BG,
                     foreground=ACCENT, font=("DejaVu Sans", 9, "bold"))

        st.configure("Title.TLabel", background=BG, foreground=INK,
                     font=("DejaVu Sans", 23, "bold"))
        st.configure("Head.TLabel", background=BG, foreground=INK,
                     font=("DejaVu Sans", 15, "bold"))
        st.configure("Kicker.TLabel", background=BG, foreground=ACCENT,
                     font=("DejaVu Sans", 10, "bold"))
        st.configure("Sub.TLabel", background=BG, foreground=MUTED,
                     font=("DejaVu Sans", 9))

        st.configure("Param.TLabel", background=PANEL, foreground=MUTED,
                     font=("DejaVu Sans", 9))
        st.configure("Value.TLabel", background=PANEL, foreground=INK,
                     font=("DejaVu Sans Mono", 9, "bold"))
        st.configure("Read.TLabel", background=PANEL, foreground=MUTED,
                     font=MONO_SM)
        st.configure("ReadVal.TLabel", background=PANEL, foreground=INK,
                     font=("DejaVu Sans Mono", 10, "bold"))
        st.configure("Unit.TLabel", background=PANEL, foreground="#6f7d90",
                     font=("DejaVu Sans Mono", 8))
        st.configure("Status.TLabel", background=PANEL, foreground=GREEN,
                     font=("DejaVu Sans Mono", 8))

        st.configure("Panel.TRadiobutton", background=PANEL, foreground=INK,
                     font=("DejaVu Sans", 9), focuscolor=PANEL)
        st.map("Panel.TRadiobutton",
               background=[("active", PANEL)],
               foreground=[("active", ACCENT)])
        st.configure("Panel.TCheckbutton", background=PANEL, foreground=INK,
                     font=("DejaVu Sans", 9), focuscolor=PANEL)
        st.map("Panel.TCheckbutton", background=[("active", PANEL)])

        st.configure("TButton", background="#273243", foreground=INK,
                     bordercolor=EDGE, font=("DejaVu Sans", 9), padding=(8, 5))
        st.map("TButton", background=[("active", "#33415a"),
                                      ("disabled", "#1e242e")],
               foreground=[("disabled", "#5a6675")])
        st.configure("TScale", background=PANEL, troughcolor="#121821",
                     bordercolor=EDGE)
        st.configure("TScrollbar", background="#273243", troughcolor=PANEL,
                     bordercolor=EDGE, arrowcolor=MUTED)


if __name__ == "__main__":
    LenzApp().mainloop()
