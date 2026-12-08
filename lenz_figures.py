"""
lenz_figures.py
===============
Colour palette and matplotlib figure construction for the Lenz's Law
simulation.

This module deliberately imports NO GUI toolkit. It builds plain
`matplotlib.figure.Figure` objects, so the same code draws the figures inside
the Tkinter window and can also render them to image files for the written
report (see `make_report_figures.py`).
"""

from __future__ import annotations

from matplotlib.figure import Figure

# ---------------------------------------------------------------------------
# Palette (single definition, shared with lenz_simulation.py)
# ---------------------------------------------------------------------------
BG     = "#0f1319"      # window background
PANEL  = "#1a2029"      # panel / figure background
EDGE   = "#2a3340"      # borders and grid lines
INK    = "#e8edf3"      # primary text
MUTED  = "#90a0b3"      # secondary text
ACCENT = "#4fc3f7"      # emf / highlight
FLUX   = "#b388ff"      # flux
NORTH  = "#e5484d"      # magnet north pole
SOUTH  = "#3b82f6"      # magnet south pole
COPPER = "#e0914a"      # coil
GREEN  = "#36b37e"      # velocity
AMBER  = "#f5a524"      # force


def style_axes(ax, title="", xlabel="", ylabel="", ylabel_color=None):
    """Apply the dark house style to one axes object."""
    ax.set_facecolor(PANEL)
    ax.grid(True, color=EDGE, lw=0.7)
    ax.tick_params(colors=MUTED, labelsize=8)
    if title:
        ax.set_title(title, color=INK, fontsize=9.5, pad=7)
    if xlabel:
        ax.set_xlabel(xlabel, color=MUTED, fontsize=8.5)
    if ylabel:
        ax.set_ylabel(ylabel, color=ylabel_color or MUTED, fontsize=8.5)
    for spine in ax.spines.values():
        spine.set_color(EDGE)
    return ax


# ---------------------------------------------------------------------------
# Screen 3 -- the equations actually implemented in the code
# ---------------------------------------------------------------------------
EQUATIONS = [
    (r"$\Phi(z)\;=\;\frac{\mu_0\,\mu\,a^{2}}{2\,(a^{2}+z^{2})^{3/2}}$",
     "(1)  flux through ONE turn of the coil"),
    (r"$\lambda(z)\;=\;N\,\Phi(z)\;=\;\mu\,K(z)$",
     "(2)  total flux linkage of an N-turn coil"),
    (r"$\varepsilon\;=\;-\,N\,\frac{d\Phi}{dt}\;=\;-\frac{d\lambda}{dt}$",
     "(3)  Faraday-Lenz law -- the MINUS SIGN is Lenz's law"),
    (r"$\varepsilon\;=\;-\,\mu\,K'(z)\,v$",
     "(4)  eq. (3) with the chain rule,  d/dt = v·d/dz"),
    (r"$I\;=\;\varepsilon\,/\,R$",
     "(5)  Ohm's law -- the sign of I is the CURRENT DIRECTION"),
    (r"$m_{coil}\;=\;N\,I\,\pi a^{2}$",
     "(6)  induced coil moment -> which face is N, which is S"),
    (r"$F\;=\;-\,\frac{\mu^{2}}{R}\,\left[K'(z)\right]^{2}\,v$",
     "(7)  force on the magnet -- always OPPOSES v"),
    (r"$P\;=\;I^{2}R\;=\;-\,F\,v$",
     "(8)  energy conservation: work done = heat dissipated"),
    (r"$\varepsilon_{max}=\frac{3}{4}\left(\frac{4}{5}\right)^{5/2}"
     r"\frac{\mu_0\,\mu\,N\,v}{a^{2}}\;\;\mathrm{at}\;\;z=\pm\frac{a}{2}$",
     "(9)  closed-form peak used to validate the simulation"),
]


def build_equations_figure(fig: Figure | None = None) -> Figure:
    """Render the governing equations with matplotlib's mathtext."""
    if fig is None:
        fig = Figure(figsize=(5.7, 6.7), dpi=100, facecolor=PANEL)
    fig.clear()
    fig.patch.set_facecolor(PANEL)

    # lay the rows out inside [bottom, top] so that tall fractions and
    # superscripts cannot be clipped by the edge of the figure
    top, bottom = 0.960, 0.045
    n = len(EQUATIONS)
    step = (top - bottom) / n
    for i, (equation, caption) in enumerate(EQUATIONS):
        y = top - (i + 0.5) * step
        fig.text(0.05, y + 0.028, equation, color=INK, fontsize=14,
                 va="center", ha="left")
        fig.text(0.05, y - 0.036, caption, color=MUTED, fontsize=8.5,
                 va="center", ha="left")
    return fig


# ---------------------------------------------------------------------------
# Screen 4 -- simulation measured against theory
# ---------------------------------------------------------------------------
def build_results_figure(fig: Figure, rep: dict) -> Figure:
    """
    Draw the four validation panels from a `lenz_validation.full_report()`
    dictionary.
    """
    fig.clear()
    fig.patch.set_facecolor(PANEL)
    fig.subplots_adjust(left=0.10, right=0.90, top=0.93, bottom=0.08,
                        hspace=0.55, wspace=0.52)
    axes = [fig.add_subplot(2, 2, i) for i in range(1, 5)]

    # (a) the emf is the negative time-derivative of the flux linkage
    f = rep["faraday"]
    ax = axes[0]
    style_axes(ax, "Flux linkage and induced emf", "time (s)",
               r"$N\Phi$ (mWb)", ylabel_color=FLUX)
    (l_flux,) = ax.plot(f["t"], f["linkage"] * 1e3, color=FLUX, lw=1.6)
    tw = ax.twinx()
    (l_emf,) = tw.plot(f["t"], f["emf"] * 1e3, color=ACCENT, lw=1.6)
    tw.axhline(0, color=MUTED, lw=0.8, ls="--")
    tw.set_ylabel(r"$\varepsilon$ (mV)", color=ACCENT, fontsize=8.5)
    tw.tick_params(colors=MUTED, labelsize=8)
    for s in tw.spines.values():
        s.set_color(EDGE)
    ax.legend([l_flux, l_emf], [r"flux linkage $N\Phi$", r"emf $\varepsilon$"],
              facecolor=PANEL, edgecolor=EDGE, labelcolor=INK, fontsize=7.5,
              loc="upper right")
    ax.text(0.03, 0.90, f"max error {f['max_rel_error_pct']:.5f} %",
            transform=ax.transAxes, color=GREEN, fontsize=8)

    # (b) peak emf vs magnet speed
    s = rep["sweep_v"]
    ax = axes[1]
    style_axes(ax, "Peak emf vs magnet speed", "speed v (m/s)",
               r"peak $|\varepsilon|$ (mV)")
    ax.plot(s["values"], s["theory_peak"] * 1e3, "-", color=MUTED, lw=1.4,
            label="theory, eq. (9)")
    ax.plot(s["values"], s["sim_peak"] * 1e3, "o", color=ACCENT, ms=5,
            label="simulation")
    ax.legend(facecolor=PANEL, edgecolor=EDGE, labelcolor=INK, fontsize=7.5,
              loc="upper left")
    ax.text(0.40, 0.08, f"$R^2$ = {s['fit_r2']:.7f}", transform=ax.transAxes,
            color=GREEN, fontsize=8)

    # (c) peak emf vs number of turns
    s = rep["sweep_N"]
    ax = axes[2]
    style_axes(ax, "Peak emf vs number of turns", "turns N",
               r"peak $|\varepsilon|$ (mV)")
    ax.plot(s["values"], s["theory_peak"] * 1e3, "-", color=MUTED, lw=1.4,
            label="theory, eq. (9)")
    ax.plot(s["values"], s["sim_peak"] * 1e3, "s", color=FLUX, ms=5,
            label="simulation")
    ax.legend(facecolor=PANEL, edgecolor=EDGE, labelcolor=INK, fontsize=7.5,
              loc="upper left")
    ax.text(0.40, 0.08, f"$R^2$ = {s['fit_r2']:.7f}", transform=ax.transAxes,
            color=GREEN, fontsize=8)

    # (d) coasting magnet: kinetic energy converted into heat
    e = rep["energy"]
    ax = axes[3]
    style_axes(ax, "Coasting magnet: energy conservation", "time (s)",
               "speed (m/s)", ylabel_color=GREEN)
    ax.plot(e["t"], e["v"], color=GREEN, lw=1.7)
    tw = ax.twinx()
    tw.plot(e["t"], e["heat_series"] * 1e3, color=AMBER, lw=1.7)
    tw.set_ylabel("energy dissipated (mJ)", color=AMBER, fontsize=8.5)
    tw.tick_params(colors=MUTED, labelsize=8)
    for s_ in tw.spines.values():
        s_.set_color(EDGE)
    ax.text(0.52, 0.30,
            f"KE lost  {e['ke_lost']*1e3:.4f} mJ\n"
            f"heat     {e['heat_dissipated']*1e3:.4f} mJ\n"
            f"error    {e['error_pct']:.5f} %",
            transform=ax.transAxes, color=GREEN, fontsize=7.5,
            family="DejaVu Sans Mono")
    return fig
