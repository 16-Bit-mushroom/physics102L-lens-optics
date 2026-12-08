"""
Matplotlib figures and the colour palette for the lens-optics project.

This module imports no GUI toolkit on purpose, so every figure can be built
either inside the Tkinter window or headlessly with the Agg backend for the
written report and the storyboard.  Keeping the palette here as well means the
window and the report cannot drift apart.
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------- palette ---
BG = "#0f1319"        # window background
PANEL = "#1a2029"     # panel / figure background
EDGE = "#2a3340"      # borders, grid
INK = "#e8edf3"       # primary text
MUTED = "#90a0b3"     # secondary text
ACCENT = "#4fc3f7"    # highlight, current value

OBJECT = "#f5a524"    # the object arrow
IMAGE_R = "#36b37e"   # a real image
IMAGE_V = "#b388ff"   # a virtual image
GLASS = "#5bc8f5"     # the lens itself
AXIS = "#55637a"      # optical axis, focal marks

RAY_PAR = "#ff7a85"   # parallel ray
RAY_CEN = "#ffd166"   # central ray
RAY_FOC = "#7ee3a0"   # focal ray
RAY_FAN = "#5b7fa6"   # fan rays
WARN = "#e5484d"

RAY_COLOURS = {
    "parallel": RAY_PAR,
    "central": RAY_CEN,
    "focal": RAY_FOC,
    "fan": RAY_FAN,
}


def style_axes(ax, title="", xlabel="", ylabel="", ylabel_color=None):
    """One consistent look for every plot in the project."""
    ax.set_facecolor(PANEL)
    for spine in ax.spines.values():
        spine.set_color(EDGE)
    ax.tick_params(colors=MUTED, labelsize=8, which="both")
    ax.grid(True, color=EDGE, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, color=INK, fontsize=10, pad=8)
    if xlabel:
        ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, color=ylabel_color or MUTED, fontsize=9)
    return ax


# -------------------------------------------------------------- equations ---
EQUATIONS = [
    (r"$\dfrac{1}{d_o} + \dfrac{1}{d_i} = \dfrac{1}{f}$",
     "Thin-lens equation, relating object distance, image\n"
     "distance and focal length."),
    (r"$d_i = \dfrac{d_o\, f}{d_o - f}$",
     "The same equation solved for where the image lands.\n"
     "This is what the simulation evaluates every frame."),
    (r"$m = -\dfrac{d_i}{d_o} = \dfrac{h_i}{h_o}$",
     "Magnification. The minus sign is the reason a real\n"
     "image always comes out upside down."),
    (r"$u' = u - \dfrac{y}{f}$",
     "How the lens bends ONE ray crossing at height y.\n"
     "Every ray in the simulation is bent by this one line."),
    (r"$x_o\, x_i = f^{\,2}$",
     "Newton's form, measured from the focal points.\n"
     "An independent check on the lens equation."),
    (r"$M(s) = T(s)\, L(f)\, T(d_o)\,;\qquad B = 0$  at the image",
     "Ray-transfer matrices. The image plane is where B vanishes,\n"
     "and there element A equals the magnification m."),
    (r"$\dfrac{1}{f} = (n-1)\left[\dfrac{1}{R_1} - \dfrac{1}{R_2} + "
     r"\dfrac{(n-1)\,t}{n R_1 R_2}\right]$",
     "Lensmaker's equation -- where f actually comes from:\n"
     "glass index, surface curvature and thickness."),
    (r"$\mathrm{BFD} = f\left[1 - \dfrac{(n-1)\,t}{n R_1}\right]$",
     "Back focal distance, measured from the rear surface\n"
     "of a real lens of finite thickness."),
    (r"$n_1 \sin\theta_1 = n_2 \sin\theta_2$",
     "Snell's law, used for the exact trace that reveals\n"
     "spherical aberration in real glass."),
]


def build_equations_figure(fig=None):
    """Screen 3: the equations, laid out as text so they never get clipped."""
    if fig is None:
        from matplotlib.figure import Figure
        fig = Figure(figsize=(5.8, 8.9), dpi=100, facecolor=PANEL)
    fig.clear()
    fig.patch.set_facecolor(PANEL)

    top, bottom = 0.965, 0.040
    n = len(EQUATIONS)
    step = (top - bottom) / n
    for i, (equation, caption) in enumerate(EQUATIONS):
        y = top - (i + 0.5) * step
        fig.text(0.04, y + 0.028, equation, color=INK,
                 fontsize=12.5, va="center", ha="left")
        # va="top" so a two-line caption always grows downward into the gap
        # rather than creeping up into the equation above it.
        fig.text(0.04, y - 0.004, caption, color=MUTED,
                 fontsize=7.8, va="top", ha="left", linespacing=1.45)
    return fig


# ---------------------------------------------------------------- results ---
def build_results_figure(fig, rep):
    """Screen 4: four panels of results from a validation report."""
    import optics_physics as op

    fig.clear()
    fig.patch.set_facecolor(PANEL)
    lens = rep["lens"]
    glass = rep["glass"]
    f = lens.f

    ax1 = fig.add_subplot(2, 2, 1)
    ax2 = fig.add_subplot(2, 2, 2)
    ax3 = fig.add_subplot(2, 2, 3)
    ax4 = fig.add_subplot(2, 2, 4)

    # (a) the conjugate curve: where the image goes as the object moves -------
    style_axes(ax1, "(a) Image distance vs object distance",
               "object distance  $d_o$  (cm)", "image distance  $d_i$  (cm)")
    left = np.linspace(0.25 * f, f - 0.02 * f, 400)      # d_o < f
    right = np.linspace(f + 0.02 * f, 6.0 * f, 400)       # d_o > f
    ax1.plot(left, [op.image_distance(f, d) for d in left],
             color=IMAGE_V, lw=2.0, label="virtual image  ($d_o < f$)")
    ax1.plot(right, [op.image_distance(f, d) for d in right],
             color=IMAGE_R, lw=2.0, label="real image  ($d_o > f$)")
    ax1.axvline(f, color=WARN, lw=1.2, ls="--")
    ax1.axhline(f, color=AXIS, lw=1.0, ls=":")
    ax1.axhline(0.0, color=AXIS, lw=1.0)
    # Set the limits BEFORE placing any text, or the labels get pushed out of
    # the visible area when the limits change underneath them.
    ax1.set_xlim(0.0, 6.0 * f)
    ax1.set_ylim(-6.0 * f, 6.0 * f)
    ax1.text(f * 0.90, 5.6 * f, "$d_o=f$:\nno image",
             color=WARN, fontsize=7.5, va="top", ha="right")
    ax1.text(5.9 * f, f * 1.25, "$d_i \\to f$", color=MUTED, fontsize=7.5,
             va="bottom", ha="right")
    leg = ax1.legend(loc="lower right", fontsize=7, facecolor=PANEL,
                     edgecolor=EDGE, framealpha=0.95)
    for t in leg.get_texts():
        t.set_color(INK)

    # (b) magnification -------------------------------------------------------
    style_axes(ax2, "(b) Magnification vs object distance",
               "object distance  $d_o$  (cm)", "magnification  $m$")
    ax2.plot(left, [op.magnification(f, d) for d in left],
             color=IMAGE_V, lw=2.0, label="virtual, upright  ($d_o < f$)")
    ax2.plot(right, [op.magnification(f, d) for d in right],
             color=IMAGE_R, lw=2.0, label="real, inverted  ($d_o > f$)")
    ax2.axhline(0.0, color=AXIS, lw=1.0)
    ax2.axhline(-1.0, color=ACCENT, lw=1.0, ls=":")
    ax2.axvline(f, color=WARN, lw=1.2, ls="--")
    ax2.axvline(2.0 * f, color=ACCENT, lw=1.0, ls=":")
    ax2.set_xlim(0.0, 6.0 * f)
    ax2.set_ylim(-6.0, 6.0)
    # The empty band above m = 0 for d_o > 2f is the only clear space here.
    ax2.text(2.1 * f, 0.9, "$d_o=2f$, $m=-1$:\nsame size, inverted",
             color=ACCENT, fontsize=7.5, va="bottom", ha="left")
    leg2 = ax2.legend(loc="lower right", fontsize=7, facecolor=PANEL,
                      edgecolor=EDGE, framealpha=0.95)
    for t in leg2.get_texts():
        t.set_color(INK)

    # (c) spherical aberration: exact refraction vs the formula ---------------
    sa = rep["aberration"]
    style_axes(ax3, "(c) Real glass: focus drifts with ray height",
               "ray height on the lens  $h$  (cm)",
               "focus behind rear surface (cm)")
    ax3.plot(sa["heights"], sa["focus"], "o-", color=OBJECT, lw=1.8, ms=3.5,
             label="exact Snell's-law trace")
    ax3.axhline(sa["bfd_cm"], color=ACCENT, lw=1.4, ls="--",
                label="paraxial BFD, eq. (7)")
    ax3.plot([sa["h_tiny_cm"]], [sa["focus_tiny_cm"]], "*", color=IMAGE_R,
             ms=13, label="near-axis ray  $h\\to0$")
    ax3.axvspan(0.0, sa["h_window_cm"], color=ACCENT, alpha=0.08)
    ax3.text(sa["h_window_cm"] * 0.5, min(sa["focus"]) + 0.12,
             "paraxial\nwindow", color=ACCENT, fontsize=7, ha="center")
    leg = ax3.legend(loc="lower left", fontsize=7, facecolor=PANEL,
                     edgecolor=EDGE, framealpha=0.95)
    for t in leg.get_texts():
        t.set_color(INK)
    ax3.text(0.97, 0.95,
             "shortfall $\\propto h^{%.2f}$ as $h\\to0$\n"
             "$R^2=%.6f$ on $k h^2$ in the window"
             % (sa["exponent_small_h"], sa["r2_paraxial"]),
             transform=ax3.transAxes, color=MUTED, fontsize=7,
             va="top", ha="right")

    # (d) the exact ray bundle through real glass -----------------------------
    style_axes(ax4, "(d) Why: outer rays bend too much",
               "position along the axis (cm)", "height (cm)")
    xf, xb = glass.vertices()
    for k in range(1, 11):
        h = glass.aperture * k / 10.0
        path, cross = op.trace_exact(glass, h, x_start=-6.0)
        if len(path) < 4:
            continue
        xs = [p[0] for p in path]
        ys = [p[1] for p in path]
        shade = 0.30 + 0.70 * k / 10.0
        ax4.plot(xs, ys, color=OBJECT, lw=1.0, alpha=shade)
        ax4.plot([x for x in xs], [-y for y in ys], color=OBJECT,
                 lw=1.0, alpha=shade)
    # outline the glass
    ys = np.linspace(-glass.aperture, glass.aperture, 160)
    front = [xf + glass._sag(glass.R1, y) for y in ys]
    back = [xb + glass._sag(glass.R2, y) for y in ys]
    ax4.plot(front, ys, color=GLASS, lw=1.6)
    ax4.plot(back, ys, color=GLASS, lw=1.6)
    ax4.fill_betweenx(ys, front, back, color=GLASS, alpha=0.16)
    ax4.axhline(0.0, color=AXIS, lw=1.0)
    ax4.axvline(xb + sa["bfd_cm"], color=ACCENT, lw=1.2, ls="--")
    ax4.text(xb + sa["bfd_cm"], glass.aperture * 0.92, " paraxial\n focus",
             color=ACCENT, fontsize=7, va="top")
    ax4.set_xlim(-6.0, xb + sa["bfd_cm"] * 1.22)
    ax4.set_ylim(-glass.aperture * 1.12, glass.aperture * 1.12)

    fig.subplots_adjust(left=0.085, right=0.975, top=0.945, bottom=0.085,
                        hspace=0.38, wspace=0.26)
    return fig


# ------------------------------------------------------- the ray diagram ---
def build_ray_diagram(ax, lens, d_o, h_o, show_fan=False, title=None):
    """Draw the Screen-2 ray diagram onto a Matplotlib axes.

    The Tk canvas cannot be captured without a display, so this is the same
    scene rendered through Matplotlib for the report and the storyboard.  It
    calls exactly the same `optics_physics` functions the live window does,
    so the two cannot show different physics.
    """
    import optics_physics as op

    info = op.classify(lens, d_o, h_o)
    d_i, h_i = info.d_i, info.h_i
    af = abs(lens.f)

    need = [d_o * 1.16, af * 2.6]
    if np.isfinite(d_i):
        need.append(min(abs(d_i) * 1.16, af * 5.0))
    x_half = max(need)

    ax.set_facecolor(PANEL)
    for spine in ax.spines.values():
        spine.set_color(EDGE)
    ax.tick_params(colors=MUTED, labelsize=7)

    # optical axis and focal points
    ax.axhline(0.0, color=AXIS, lw=1.0, zorder=1)
    for mult, name in ((1.0, "F"), (2.0, "2F")):
        for sign in (-1.0, 1.0):
            x = sign * mult * af
            if abs(x) > x_half:
                continue
            ax.plot([x], [0.0], "o", color=AXIS, ms=4, zorder=2)
            ax.annotate(name, (x, 0.0), textcoords="offset points",
                        xytext=(0, 7), ha="center", va="bottom",
                        color=MUTED, fontsize=6.5, zorder=2)

    # rays
    if show_fan:
        for ray in op.ray_fan(lens, d_o, h_o, x_half, count=11):
            xs = [p[0] for p in ray.solid]
            ys = [p[1] for p in ray.solid]
            ax.plot(xs, ys, color=RAY_FAN, lw=0.7, alpha=0.75, zorder=3)
    for ray in op.principal_rays(lens, d_o, h_o, x_half):
        colour = RAY_COLOURS.get(ray.key, RAY_FAN)
        outside = abs(ray.solid[1][1]) > lens.aperture
        ax.plot([p[0] for p in ray.solid], [p[1] for p in ray.solid],
                color=colour, lw=1.0 if outside else 1.5,
                ls=":" if outside else "-", alpha=0.6 if outside else 1.0,
                zorder=4)
        if ray.dashed:
            ax.plot([p[0] for p in ray.dashed], [p[1] for p in ray.dashed],
                    color=colour, lw=1.0, ls=(0, (4, 3)), alpha=0.9, zorder=4)

    # the lens itself
    ys = np.linspace(-lens.aperture, lens.aperture, 120)
    bulge = x_half * 0.055
    s = (1.0 - (ys / lens.aperture) ** 2) * bulge
    if lens.converging:
        left, right = -s, s
    else:
        left, right = -bulge + s, bulge - s
    ax.fill_betweenx(ys, left, right, color=GLASS, alpha=0.22, zorder=5)
    ax.plot(left, ys, color=GLASS, lw=1.6, zorder=6)
    ax.plot(right, ys, color=GLASS, lw=1.6, zorder=6)

    # object and image arrows
    ax.annotate("", xy=(-d_o, h_o), xytext=(-d_o, 0.0),
                arrowprops=dict(arrowstyle="-|>", color=OBJECT, lw=2.2),
                zorder=7)
    # Labels are placed in OFFSET POINTS, not data coordinates: the two
    # axes have wildly different scales, so a data-space offset would be
    # huge in one direction and invisible in the other.
    ax.annotate("object", (-d_o, h_o), textcoords="offset points",
                xytext=(0, 11), ha="center", va="bottom",
                color=OBJECT, fontsize=7, zorder=9)

    drawn = np.isfinite(d_i) and abs(d_i) <= x_half
    if drawn:
        colour = IMAGE_R if info.nature == "real" else IMAGE_V
        ax.annotate("", xy=(d_i, h_i), xytext=(d_i, 0.0),
                    arrowprops=dict(arrowstyle="-|>", color=colour, lw=2.2,
                                    linestyle="-" if info.nature == "real"
                                    else "--"),
                    zorder=7)
        ax.annotate("image", (d_i, h_i), textcoords="offset points",
                    xytext=(0, -11 if h_i < 0 else 11),
                    ha="center", va="top" if h_i < 0 else "bottom",
                    color=colour, fontsize=7, zorder=9)

    # The extra margin is room for the "object" / "image" labels, which sit
    # just outside each arrow tip.
    y_need = [lens.aperture * 1.32, abs(h_o) * 1.62]
    if drawn:
        y_need.append(min(abs(h_i) * 1.38, lens.aperture * 4.0))
    y_half = max(y_need)
    ax.set_xlim(-x_half, x_half)
    ax.set_ylim(-y_half, y_half)

    if info.nature == "at infinity":
        head = "NO IMAGE  -  object sits on F"
        colour = WARN
    else:
        colour = IMAGE_R if info.nature == "real" else IMAGE_V
        head = "%s . %s . %.2fx %s" % (info.nature.upper(),
                                       info.orientation, abs(info.m),
                                       info.size)
        if not drawn:
            head += "   (at d_i = %.0f cm, off the plot)" % d_i
    ax.set_title(title or head, color=colour, fontsize=9, pad=6)
    ax.text(0.015, 0.03,
            "f = %+.1f cm   $d_o$ = %.1f cm   $d_i$ = %s cm   m = %s"
            % (lens.f, d_o,
               "inf" if not np.isfinite(d_i) else "%.1f" % d_i,
               "inf" if not np.isfinite(info.m) else "%.2f" % info.m),
            transform=ax.transAxes, color=MUTED, fontsize=7, va="bottom")
    return info


def build_conditions_figure(fig=None):
    """The five everyday cases, which are the 'different conditions' the
    presentation has to demonstrate.  Same lens, object moved."""
    import optics_physics as op

    if fig is None:
        from matplotlib.figure import Figure
        fig = Figure(figsize=(12.6, 7.4), dpi=100, facecolor=PANEL)
    fig.clear()
    fig.patch.set_facecolor(PANEL)

    conv = op.ThinLens(f=12.0, aperture=4.0)
    div = op.ThinLens(f=-12.0, aperture=4.0)
    cases = [
        (conv, 60.0, 2.0, "Camera / eye:  object far beyond 2F"),
        (conv, 24.0, 2.0, "Photocopier:  object exactly at 2F"),
        (conv, 16.0, 2.0, "Projector:  object between F and 2F"),
        (conv, 12.0, 2.0, "Object exactly on F:  no image"),
        (conv, 7.0, 2.0, "Magnifying glass:  object inside F"),
        (div, 24.0, 2.0, "Diverging lens:  always virtual and smaller"),
    ]
    for i, (lens, d_o, h_o, label) in enumerate(cases):
        ax = fig.add_subplot(2, 3, i + 1)
        info = build_ray_diagram(ax, lens, d_o, h_o, show_fan=False)
        ax.set_title(label, color=INK, fontsize=9, pad=6)
        colour = (WARN if info.nature == "at infinity"
                  else IMAGE_R if info.nature == "real" else IMAGE_V)
        ax.text(0.985, 0.955,
                info.nature.upper() if info.nature == "at infinity"
                else "%s, %s, %s" % (info.nature, info.orientation, info.size),
                transform=ax.transAxes, color=colour, fontsize=7.5,
                va="top", ha="right")
    fig.subplots_adjust(left=0.04, right=0.985, top=0.945, bottom=0.05,
                        hspace=0.30, wspace=0.17)
    return fig
