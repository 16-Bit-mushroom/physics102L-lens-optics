"""
Stage 5 testing and validation for the lens-optics simulation.
==============================================================

Every check here compares two *different* computations of the same quantity,
so agreement is evidence and not a restatement:

  1. RAY GEOMETRY vs THE LENS FORMULA
     Where the three principal rays actually cross, found by intersecting
     straight lines, against d_i and h_i from 1/d_o + 1/d_i = 1/f.

  2. RAY FAN CONVERGENCE
     Every ray that leaves the object tip and clears the aperture, bent one
     at a time by u' = u - y/f, must reach that same point.

  3. ABCD MATRIX METHOD
     The image plane located by solving B = 0, the magnification read off the
     A element, and det M = 1 -- none of which uses the lens formula.

  4. NEWTON'S FORM
     x_o x_i = f^2, an identity that is not how d_i was computed.

  5. THE TEXTBOOK CASE TABLE
     All five regions of a converging lens plus the diverging lens, checked
     against what a physics textbook states for real/virtual,
     upright/inverted and enlarged/reduced.

  6. CONJUGATE RECIPROCITY
     Put the object where the image was and the image lands where the object
     was.  Light does not care which way it runs.

  7. REAL GLASS vs THE PARAXIAL FORMULA
     Rays pushed through two spherical surfaces with the full vector form of
     Snell's law focus closer than the formula predicts, by an amount that
     grows as h^2 and vanishes as h -> 0.  This is the one test with a real
     numerical residual: it shows the lensmaker's equation is the paraxial
     limit of actual refraction, not a separate rule.

Run it on its own:   python3 optics_validation.py
"""

from __future__ import annotations

import math
import sys

import optics_physics as op

# The lens the simulation opens with.
DEFAULT_LENS = op.ThinLens(f=12.0, aperture=4.0)
DEFAULT_GLASS = op.SphericalLens(n=1.52, R1=12.0, R2=-12.0, t=1.6, aperture=4.0)

TOL = 1.0e-9


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def _line_intersect(p1, p2, p3, p4):
    """Intersection of the infinite lines p1p2 and p3p4, or None if parallel."""
    (x1, y1), (x2, y2) = p1, p2
    (x3, y3), (x4, y4) = p3, p4
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1.0e-14:
        return None
    a = x1 * y2 - y1 * x2
    b = x3 * y4 - y3 * x4
    return ((a * (x3 - x4) - (x1 - x2) * b) / den,
            (a * (y3 - y4) - (y1 - y2) * b) / den)


def _fit_power_law(hs, vals, power):
    """Least-squares k for vals = k * h**power, plus R^2 of that fit."""
    num = sum(h ** power * v for h, v in zip(hs, vals))
    den = sum(h ** (2 * power) for h in hs)
    k = num / den
    mean = sum(vals) / len(vals)
    ss_res = sum((v - k * h ** power) ** 2 for h, v in zip(hs, vals))
    ss_tot = sum((v - mean) ** 2 for v in vals)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0.0 else 1.0
    return k, r2


# ----------------------------------------------------------------------------
# 1. ray geometry vs the lens formula
# ----------------------------------------------------------------------------
def test_ray_geometry(cases=None):
    """Intersect the principal rays pairwise; compare with d_i and h_i."""
    if cases is None:
        cases = [(12.0, 36.0, 2.0), (12.0, 24.0, 2.0), (12.0, 18.0, 2.0),
                 (12.0, 13.0, 1.5), (12.0, 6.0, 2.0), (12.0, 3.0, 1.0),
                 (-12.0, 6.0, 2.0), (-12.0, 24.0, 2.0), (-18.0, 40.0, 3.0)]
    rows = []
    worst = 0.0
    for f, d_o, h_o in cases:
        lens = op.ThinLens(f=f, aperture=4.0)
        d_i = op.image_distance(f, d_o)
        h_i = op.image_height(f, d_o, h_o)
        rays = op.principal_rays(lens, d_o, h_o, x_right=abs(d_i) + 40.0)
        segs = [(r.solid[1], r.solid[2]) for r in rays]
        err = 0.0
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                pt = _line_intersect(segs[i][0], segs[i][1],
                                     segs[j][0], segs[j][1])
                if pt is None:
                    continue
                err = max(err, math.hypot(pt[0] - d_i, pt[1] - h_i))
        rows.append({"f": f, "d_o": d_o, "h_o": h_o, "d_i": d_i, "h_i": h_i,
                     "n_rays": len(rays), "err_cm": err})
        worst = max(worst, err)
    return {"rows": rows, "worst_cm": worst, "passed": worst < 1.0e-8}


# ----------------------------------------------------------------------------
# 2. ray fan convergence
# ----------------------------------------------------------------------------
def test_fan_convergence(cases=None):
    if cases is None:
        cases = [(12.0, 36.0, 2.0), (12.0, 18.0, 2.0), (12.0, 6.0, 2.0),
                 (-12.0, 20.0, 2.0), (-8.0, 5.0, 1.0)]
    rows, worst = [], 0.0
    for f, d_o, h_o in cases:
        lens = op.ThinLens(f=f, aperture=4.0)
        res = op.convergence_residual(lens, d_o, h_o, count=41)
        rows.append({"f": f, "d_o": d_o, "h_o": h_o, "residual_cm": res})
        worst = max(worst, res)
    return {"rows": rows, "worst_cm": worst, "passed": worst < 1.0e-9}


# ----------------------------------------------------------------------------
# 3. ABCD matrix method
# ----------------------------------------------------------------------------
def test_abcd(cases=None):
    if cases is None:
        cases = [(12.0, 36.0), (12.0, 18.0), (12.0, 6.0), (12.0, 3.0),
                 (-12.0, 24.0), (-12.0, 6.0), (-18.0, 40.0)]
    rows = []
    worst_d, worst_m, worst_det = 0.0, 0.0, 0.0
    for f, d_o in cases:
        d_formula = op.image_distance(f, d_o)
        d_matrix = op.abcd_image_distance(f, d_o)
        m_formula = op.magnification(f, d_o)
        m_matrix = op.abcd_magnification(f, d_o)
        det = op.mat_determinant(op.abcd_system(f, d_o, d_matrix))
        ed = abs(d_matrix - d_formula)
        em = abs(m_matrix - m_formula)
        edet = abs(det - 1.0)
        rows.append({"f": f, "d_o": d_o, "d_formula": d_formula,
                     "d_matrix": d_matrix, "m_formula": m_formula,
                     "m_matrix": m_matrix, "det": det,
                     "err_d": ed, "err_m": em})
        worst_d = max(worst_d, ed)
        worst_m = max(worst_m, em)
        worst_det = max(worst_det, edet)
    return {"rows": rows, "worst_d": worst_d, "worst_m": worst_m,
            "worst_det": worst_det,
            "passed": worst_d < 1.0e-9 and worst_m < 1.0e-12
                      and worst_det < 1.0e-12}


# ----------------------------------------------------------------------------
# 4. Newton's form
# ----------------------------------------------------------------------------
def test_newton(f_values=(12.0, 25.0, -12.0, -30.0)):
    rows, worst = [], 0.0
    for f in f_values:
        for d_o in (3.0, 7.5, 13.0, 18.0, 30.0, 55.0, 120.0):
            if abs(d_o - f) < 1.0e-6:
                continue
            prod = op.newton_product(f, d_o)
            rel = abs(prod - f * f) / (f * f)
            rows.append({"f": f, "d_o": d_o, "product": prod,
                         "f_squared": f * f, "rel_err": rel})
            worst = max(worst, rel)
    return {"rows": rows, "worst_rel": worst, "passed": worst < 1.0e-12}


# ----------------------------------------------------------------------------
# 5. the textbook case table
# ----------------------------------------------------------------------------
# (lens f, object distance, expected nature/orientation/size)
TEXTBOOK = [
    (12.0, 40.0, "real", "inverted", "reduced"),
    (12.0, 24.0, "real", "inverted", "same size"),
    (12.0, 18.0, "real", "inverted", "enlarged"),
    (12.0, 13.0, "real", "inverted", "enlarged"),
    (12.0, 11.0, "virtual", "upright", "enlarged"),
    (12.0, 6.0, "virtual", "upright", "enlarged"),
    (-12.0, 4.0, "virtual", "upright", "reduced"),
    (-12.0, 12.0, "virtual", "upright", "reduced"),
    (-12.0, 60.0, "virtual", "upright", "reduced"),
]


def test_textbook_table():
    rows, ok = [], True
    for f, d_o, nature, orient, size in TEXTBOOK:
        lens = op.ThinLens(f=f, aperture=4.0)
        info = op.classify(lens, d_o, 2.0)
        match = (info.nature == nature and info.orientation == orient
                 and info.size == size)
        ok = ok and match
        rows.append({"f": f, "d_o": d_o, "d_i": info.d_i, "m": info.m,
                     "nature": info.nature, "orientation": info.orientation,
                     "size": info.size, "expected": (nature, orient, size),
                     "case": info.case, "use": info.use, "match": match})
    # The object exactly on the focal point must give no image.
    inf_info = op.classify(op.ThinLens(f=12.0), 12.0, 2.0)
    inf_ok = inf_info.nature == "at infinity"
    return {"rows": rows, "infinity_ok": inf_ok, "passed": ok and inf_ok}


# ----------------------------------------------------------------------------
# 6. conjugate reciprocity
# ----------------------------------------------------------------------------
def test_reciprocity(f_values=(12.0, 25.0), d_values=(14.0, 18.0, 30.0, 80.0)):
    rows, worst = [], 0.0
    for f in f_values:
        for d_o in d_values:
            d_i = op.image_distance(f, d_o)
            if d_i <= 0.0:
                continue
            back = op.image_distance(f, d_i)
            rel = abs(back - d_o) / d_o
            rows.append({"f": f, "d_o": d_o, "d_i": d_i, "back": back,
                         "rel_err": rel})
            worst = max(worst, rel)
    return {"rows": rows, "worst_rel": worst, "passed": worst < 1.0e-12}


# ----------------------------------------------------------------------------
# 7. real glass vs the paraxial formula
# ----------------------------------------------------------------------------
def test_spherical_aberration(glass=None):
    """Exact Snell refraction against the lensmaker's equation.

    Three things are asserted, in increasing sharpness:

      * a very narrow ray (h = aperture/400) focuses at the paraxial back
        focal distance of eq. (7), to within a micron or so;
      * across the paraxial window (h <= aperture/4) the shortfall follows
        k h^2 closely;
      * the log-log slope of the shortfall against h tends to 2 at small h,
        which is the leading order of longitudinal spherical aberration.

    Note what is deliberately NOT asserted: that k h^2 fits the whole
    aperture.  It does not, and it should not -- at h/R ~ 1/3 the h^4 term
    is no longer small.  The fit quality falling off at the rim is the
    paraxial approximation visibly running out, which is the point.
    """
    if glass is None:
        glass = DEFAULT_GLASS
    bfd = glass.back_focal_distance()

    # A near-axis probe, to show eq. (7) is recovered in the limit.
    h_tiny = glass.aperture / 400.0
    _, cross_tiny = op.trace_exact(glass, h_tiny)
    # trace_exact returns an absolute x; the back focal distance is measured
    # from the rear vertex, so re-reference it before comparing.
    _, x_back = glass.vertices()
    focus_tiny = cross_tiny - x_back
    err_tiny = bfd - focus_tiny

    heights = [glass.aperture * k / 20.0 for k in range(1, 21)]
    data = op.spherical_aberration(glass, heights)
    hs = [h for h, _ in data]
    focus = [v for _, v in data]
    ab = [bfd - v for v in focus]            # positive: focuses too short

    # Paraxial window only: the regime the formula actually claims.
    h_window = glass.aperture / 4.0
    pw = [(h, a) for h, a in zip(hs, ab) if h <= h_window]
    k_par, r2_par = _fit_power_law([h for h, _ in pw], [a for _, a in pw], 2)

    # Whole aperture, reported as context rather than asserted.
    k_all, r2_all = _fit_power_law(hs, ab, 2)
    _, r2_lin = _fit_power_law(hs, ab, 1)

    # Local log-log slope between the two smallest traced heights.
    exponent = (math.log(ab[1] / ab[0]) / math.log(hs[1] / hs[0])
                if len(ab) > 1 and ab[0] > 0.0 else float("nan"))

    return {
        "makeable": glass.is_makeable(),
        "edge_thickness_cm": glass.edge_thickness(),
        "f_thick_cm": glass.focal_length(),
        "f_thin_cm": glass.thin_focal_length(),
        "bfd_cm": bfd,
        "heights": hs, "focus": focus, "aberration": ab,
        "h_tiny_cm": h_tiny, "focus_tiny_cm": focus_tiny,
        "err_tiny_cm": err_tiny,
        "h_window_cm": h_window, "k_paraxial": k_par, "r2_paraxial": r2_par,
        "k_all": k_all, "r2_all": r2_all, "r2_linear": r2_lin,
        "exponent_small_h": exponent,
        "max_aberration_cm": max(ab),
        "passed": (glass.is_makeable()
                   and abs(err_tiny) < 1.0e-3
                   and r2_par > 0.9999
                   and abs(exponent - 2.0) < 0.05),
    }


# ----------------------------------------------------------------------------
# the whole report
# ----------------------------------------------------------------------------
def full_report(lens=None, glass=None) -> dict:
    """Run every test.  Shared by the Results screen and the terminal."""
    lens = lens or DEFAULT_LENS
    glass = glass or DEFAULT_GLASS
    return {
        "lens": lens,
        "glass": glass,
        "geometry": test_ray_geometry(),
        "fan": test_fan_convergence(),
        "abcd": test_abcd(),
        "newton": test_newton(),
        "textbook": test_textbook_table(),
        "reciprocity": test_reciprocity(),
        "aberration": test_spherical_aberration(glass),
    }


def format_report(rep: dict) -> tuple[str, bool]:
    """Render the report as plain text.  Returns (text, everything_passed)."""
    L: list[str] = []
    ok = True

    def head(n, title, passed):
        nonlocal ok
        ok = ok and passed
        L.append("")
        L.append("%d. %s" % (n, title.upper()))
        L.append("   %s" % ("-" * (len(title) + 3)))
        L.append("   result: %s" % ("PASS" if passed else "FAIL"))

    lens, glass = rep["lens"], rep["glass"]
    L.append("=" * 74)
    L.append("LENS OPTICS SIMULATION -- VALIDATION REPORT")
    L.append("=" * 74)
    L.append("Thin lens under test : f = %+.2f cm (%s), aperture %.2f cm"
             % (lens.f, lens.kind, lens.aperture))
    L.append("Real glass under test: n = %.3f, R1 = %+.2f cm, R2 = %+.2f cm, "
             "t = %.2f cm" % (glass.n, glass.R1, glass.R2, glass.t))
    L.append("All distances in centimetres.")

    # 1
    g = rep["geometry"]
    head(1, "Ray geometry vs the thin-lens equation", g["passed"])
    L.append("   Where the principal rays actually cross, against d_i and h_i")
    L.append("   from 1/d_o + 1/d_i = 1/f.  Straight-line geometry vs algebra.")
    L.append("")
    L.append("      f      d_o     rays      d_i        h_i      miss (cm)")
    for r in g["rows"]:
        L.append("   %+7.2f %7.2f %6d %10.4f %10.4f %12.2e"
                 % (r["f"], r["d_o"], r["n_rays"], r["d_i"], r["h_i"],
                    r["err_cm"]))
    L.append("   worst miss: %.3e cm" % g["worst_cm"])

    # 2
    fa = rep["fan"]
    head(2, "Ray fan convergence", fa["passed"])
    L.append("   41 rays per case, spread across the whole aperture, each bent")
    L.append("   individually by u' = u - y/f.  All must hit the image point.")
    L.append("")
    L.append("      f      d_o     h_o    worst residual (cm)")
    for r in fa["rows"]:
        L.append("   %+7.2f %7.2f %7.2f %18.2e"
                 % (r["f"], r["d_o"], r["h_o"], r["residual_cm"]))
    L.append("   worst residual: %.3e cm  (ideal thin lens: exact)"
             % fa["worst_cm"])

    # 3
    ab = rep["abcd"]
    head(3, "ABCD ray-transfer matrix method", ab["passed"])
    L.append("   Image plane from solving B = 0, magnification from the A")
    L.append("   element, det M = 1.  The lens formula is never used.")
    L.append("")
    L.append("      f      d_o    d_i formula   d_i matrix     m formula"
             "    m matrix    det M")
    for r in ab["rows"]:
        L.append("   %+7.2f %7.2f %13.5f %12.5f %13.5f %11.5f %8.5f"
                 % (r["f"], r["d_o"], r["d_formula"], r["d_matrix"],
                    r["m_formula"], r["m_matrix"], r["det"]))
    L.append("   worst error: d_i %.3e cm, m %.3e, det %.3e"
             % (ab["worst_d"], ab["worst_m"], ab["worst_det"]))

    # 4
    nw = rep["newton"]
    head(4, "Newton's form  x_o * x_i = f^2", nw["passed"])
    L.append("   An identity the simulation never used to find d_i, checked")
    L.append("   over %d combinations of f and d_o." % len(nw["rows"]))
    L.append("   worst relative error: %.3e" % nw["worst_rel"])

    # 5
    tb = rep["textbook"]
    head(5, "Textbook case table", tb["passed"])
    L.append("   Every region of the converging lens plus the diverging lens,")
    L.append("   against what the textbook states.")
    L.append("")
    L.append("      f      d_o        d_i       m    predicted"
             "                     expected          ")
    for r in tb["rows"]:
        got = "%s/%s/%s" % (r["nature"], r["orientation"], r["size"])
        exp = "%s/%s/%s" % r["expected"]
        L.append("   %+7.2f %7.2f %10.3f %7.3f  %-30s %-28s %s"
                 % (r["f"], r["d_o"], r["d_i"], r["m"], got, exp,
                    "ok" if r["match"] else "MISMATCH"))
    L.append("   object exactly on F gives no image: %s"
             % ("ok" if tb["infinity_ok"] else "FAILED"))

    # 6
    rc = rep["reciprocity"]
    head(6, "Conjugate reciprocity", rc["passed"])
    L.append("   Put the object where the image was; the image must land where")
    L.append("   the object was.  Light runs the same way backwards.")
    L.append("")
    L.append("      f      d_o        d_i    object recovered   rel error")
    for r in rc["rows"]:
        L.append("   %+7.2f %7.2f %10.4f %18.4f %12.2e"
                 % (r["f"], r["d_o"], r["d_i"], r["back"], r["rel_err"]))
    L.append("   worst relative error: %.3e" % rc["worst_rel"])

    # 7
    sa = rep["aberration"]
    head(7, "Real glass vs the paraxial formula", sa["passed"])
    L.append("   Rays traced through two spherical surfaces with the full")
    L.append("   vector form of Snell's law -- no paraxial approximation.")
    L.append("")
    L.append("   lensmaker f (thick t = %.2f cm) : %10.5f cm"
             % (glass.t, sa["f_thick_cm"]))
    L.append("   lensmaker f (thin limit t = 0)  : %10.5f cm" % sa["f_thin_cm"])
    L.append("   paraxial back focal distance    : %10.5f cm" % sa["bfd_cm"])
    L.append("   edge thickness at the rim       : %10.5f cm  (must be > 0)"
             % sa["edge_thickness_cm"])
    L.append("")
    L.append("     ray height   focus behind rear vertex   shortfall")
    step = max(1, len(sa["heights"]) // 10)
    for i in range(0, len(sa["heights"]), step):
        L.append("      %7.3f cm %20.5f cm %12.5f cm"
                 % (sa["heights"][i], sa["focus"][i], sa["aberration"][i]))
    L.append("")
    L.append("   A near-axis ray (h = %.4f cm) focuses at %.5f cm, which is"
             % (sa["h_tiny_cm"], sa["focus_tiny_cm"]))
    L.append("   %.2e cm from the paraxial prediction of eq. (7).  Exact"
             % abs(sa["err_tiny_cm"]))
    L.append("   refraction therefore reproduces the lensmaker's equation in")
    L.append("   the paraxial limit; the formula is that limit, not a rule of")
    L.append("   its own.")
    L.append("")
    L.append("   shortfall vs h^2, paraxial window h <= %.2f cm:" % sa["h_window_cm"])
    L.append("        k = %.6f /cm, R^2 = %.8f" % (sa["k_paraxial"], sa["r2_paraxial"]))
    L.append("   local log-log slope at the two smallest heights: %.4f"
             % sa["exponent_small_h"])
    L.append("        (2 is the leading order of longitudinal spherical")
    L.append("         aberration, so this is the exponent being measured,")
    L.append("         not assumed)")
    L.append("")
    L.append("   Across the FULL aperture the same h^2 fit gives R^2 = %.8f,"
             % sa["r2_all"])
    L.append("   and a straight-line fit only %.8f.  The h^2 law degrading at"
             % sa["r2_linear"])
    L.append("   the rim is the paraxial approximation running out, which is")
    L.append("   expected at h/R = %.2f and is not treated as a failure."
             % (sa["heights"][-1] / abs(rep["glass"].R1)))
    L.append("   largest shortfall at the rim: %.5f cm" % sa["max_aberration_cm"])
    L.append("")
    L.append("=" * 74)
    L.append("OVERALL: %s" % ("ALL TESTS PASSED" if ok else "SOME TESTS FAILED"))
    L.append("=" * 74)
    return "\n".join(L), ok


if __name__ == "__main__":
    text, passed = format_report(full_report())
    print(text)
    sys.exit(0 if passed else 1)
