"""
Lens Optics: ray tracing through converging and diverging lenses
================================================================

Physics core.  This module imports no graphics toolkit, so every equation
below can be tested on its own -- Stage 2 of the project brief: "Ensure that
the physics calculations are correct before incorporating animations and
interactive features."

SIGN CONVENTION  (Gaussian, "real-is-positive")
-----------------------------------------------
  * Light travels left to right.  The thin lens sits at x = 0.
  * The object sits at x = -d_o, so d_o > 0 for a real object.
  * The image sits at x = +d_i.
        d_i > 0  ->  real image,    to the RIGHT of the lens
        d_i < 0  ->  virtual image, to the LEFT  of the lens
  * f > 0  converging (convex) lens;   f < 0  diverging (concave) lens.
  * Heights are measured +y upward.  h_o > 0 is an upright object.
  * Surface radii: R > 0 when the centre of curvature lies to the RIGHT of
    that surface's vertex.

GOVERNING EQUATIONS
-------------------
 (1) Thin-lens equation              1/d_o + 1/d_i = 1/f
     solved for the image            d_i = d_o f / (d_o - f)

 (2) Transverse magnification        m = -d_i / d_o = h_i / h_o

 (3) Image height                    h_i = m h_o

 (4) Thin-lens refraction of a ray crossing the lens at height y:
     its slope changes by            u' = u - y/f
     This paraxial law is the ONLY optics the animation itself uses; every
     ray on screen is bent by this one line.

 (5) Newton's form                   x_o x_i = f^2
     with x_o = d_o - f measured from the front focal point F1 and
     x_i = d_i - f measured from the back focal point F2.

 (6) Ray-transfer (ABCD) matrix of lens plus two free-space gaps:
         M(s) = T(s) . L(f) . T(d_o)
         T(d) = [[1, d], [0, 1]]        L(f) = [[1, 0], [-1/f, 1]]
     The image plane is the s where B = 0; there A = m, and det M = 1 always.

 (7) Lensmaker's equation, thick lens of centre thickness t:
         1/f = (n-1) [ 1/R1 - 1/R2 + (n-1) t / (n R1 R2) ]
     Back focal distance measured from the rear vertex:
         BFD = f [ 1 - (n-1) t / (n R1) ]

 (8) Snell's law, used for the exact (non-paraxial) trace that exposes
     spherical aberration:           n1 sin(th1) = n2 sin(th2)
     Vector form, unit incident d and unit normal n facing the incoming ray:
         c1 = -d.n,   r = n1/n2,   c2 = sqrt(1 - r^2 (1 - c1^2))
         d' = r d + (r c1 - c2) n

UNITS
-----
 Distances and heights are in centimetres (cm), the natural scale for an
 optical bench.  Refractive index is dimensionless.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

# How close d_o may come to f before we call the image "at infinity" [cm].
F_TOL = 1.0e-9


# ----------------------------------------------------------------------------
# The thin lens
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class ThinLens:
    """An ideal thin lens on the axis at x = 0."""

    f: float = 12.0          # focal length [cm]; >0 converging, <0 diverging
    aperture: float = 4.0    # half-height of the glass [cm]

    @property
    def converging(self) -> bool:
        return self.f > 0.0

    @property
    def kind(self) -> str:
        return "converging" if self.f > 0.0 else "diverging"

    def refract_slope(self, y: float, u: float) -> float:
        """Eq. (4): new slope of a ray crossing the lens at height y."""
        return u - y / self.f

    def front_focus(self) -> float:
        """x of the front focal point F1."""
        return -self.f

    def back_focus(self) -> float:
        """x of the back focal point F2."""
        return self.f

    def with_(self, **kw) -> "ThinLens":
        return replace(self, **kw)


# ----------------------------------------------------------------------------
# The object/image relationship
# ----------------------------------------------------------------------------
def image_distance(f: float, d_o: float) -> float:
    """Eq. (1).  Returns +-inf when the object sits on the focal point."""
    denom = d_o - f
    if abs(denom) < F_TOL:
        return math.inf
    return d_o * f / denom


def magnification(f: float, d_o: float) -> float:
    """Eq. (2).  Returns +-inf when the image is at infinity."""
    d_i = image_distance(f, d_o)
    if math.isinf(d_i):
        return math.inf
    return -d_i / d_o


def image_height(f: float, d_o: float, h_o: float) -> float:
    """Eq. (3)."""
    m = magnification(f, d_o)
    if math.isinf(m):
        return math.inf
    return m * h_o


def newton_product(f: float, d_o: float) -> float:
    """Eq. (5): x_o * x_i, which must equal f**2 for every d_o."""
    d_i = image_distance(f, d_o)
    if math.isinf(d_i):
        return math.inf
    return (d_o - f) * (d_i - f)


@dataclass(frozen=True)
class ImageInfo:
    """Everything the GUI and the report need to say about one image."""

    d_i: float
    m: float
    h_i: float
    nature: str          # "real" | "virtual" | "at infinity"
    orientation: str     # "upright" | "inverted" | "-"
    size: str            # "enlarged" | "reduced" | "same size" | "-"
    side: str            # which side of the lens it falls on
    projectable: bool    # can it be caught on a screen?
    case: str            # the textbook case, named
    use: str             # the everyday instrument that works this way


def classify(lens: ThinLens, d_o: float, h_o: float = 1.0) -> ImageInfo:
    """Full description of the image, including the standard textbook case.

    This is the single place the real/virtual, upright/inverted and
    enlarged/reduced wording is decided, so the animation, the readouts and
    the validation table can never disagree with each other.
    """
    f = lens.f
    d_i = image_distance(f, d_o)
    m = magnification(f, d_o)

    if math.isinf(d_i):
        return ImageInfo(
            d_i=math.inf, m=math.inf, h_i=math.inf,
            nature="at infinity", orientation="-", size="-",
            side="no image forms", projectable=False,
            case="object at F: rays leave the lens parallel",
            use="collimator / spotlight",
        )

    nature = "real" if d_i > 0.0 else "virtual"
    orientation = "inverted" if m < 0.0 else "upright"
    am = abs(m)
    if abs(am - 1.0) < 1.0e-9:
        size = "same size"
    elif am > 1.0:
        size = "enlarged"
    else:
        size = "reduced"
    side = "right of the lens" if d_i > 0.0 else "left of the lens"

    if lens.converging:
        if d_o > 2.0 * f + 1.0e-9:
            case = "object beyond 2F"
            use = "camera / eye"
        elif abs(d_o - 2.0 * f) <= 1.0e-9:
            case = "object at 2F"
            use = "1:1 copier"
        elif d_o > f:
            case = "object between F and 2F"
            use = "projector"
        else:
            case = "object inside F"
            use = "magnifying glass"
    else:
        case = "diverging lens, any object distance"
        use = "door peephole / myopia correction"

    return ImageInfo(
        d_i=d_i, m=m, h_i=m * h_o,
        nature=nature, orientation=orientation, size=size, side=side,
        projectable=(d_i > 0.0), case=case, use=use,
    )


# ----------------------------------------------------------------------------
# Ray tracing (paraxial thin lens) -- what the animation draws
# ----------------------------------------------------------------------------
Point = tuple[float, float]


@dataclass
class Ray:
    """One ray's path through the scene.

    `solid` is the light's actual path, in order of propagation.
    `dashed` is the backward extension the eye follows when the image is
    virtual -- no light travels along it, which is exactly why a virtual
    image cannot be caught on a screen.
    """

    name: str
    solid: list[Point]
    dashed: list[Point]
    key: str          # colour key for the GUI


def _trace_one(lens: ThinLens, d_o: float, h_start: float, u: float,
               x_right: float, d_i: float, name: str, key: str) -> Ray:
    """Propagate one ray from the object plane, through the lens, to x_right.

    Every ray in the simulation -- the three principal rays and every ray of
    the fan -- goes through this one function, so they are all bent by eq. (4)
    and nothing is special-cased for appearance.
    """
    y_lens = h_start + u * d_o
    u_out = lens.refract_slope(y_lens, u)

    solid = [(-d_o, h_start), (0.0, y_lens),
             (x_right, y_lens + u_out * x_right)]

    dashed: list[Point] = []
    if not math.isinf(d_i) and d_i < 0.0:
        # Virtual image: extend the outgoing ray backwards to x = d_i.
        dashed = [(0.0, y_lens), (d_i, y_lens + u_out * d_i)]

    return Ray(name=name, solid=solid, dashed=dashed, key=key)


def principal_rays(lens: ThinLens, d_o: float, h_o: float,
                   x_right: float) -> list[Ray]:
    """The three construction rays from the tip of the object.

    1. PARALLEL ray  -- leaves parallel to the axis, so it must pass through
       the back focal point F2 after the lens.
    2. FOCAL ray     -- aimed at the front focal point F1, so it must leave
       parallel to the axis.
    3. CENTRAL ray   -- straight through the centre of the lens, undeviated
       (it crosses at y = 0, and eq. (4) leaves a y = 0 ray alone).

    All three are propagated by `_trace_one`; their famous properties are a
    *consequence* of eq. (4), not hard-coded.  Where they cross is the image.
    """
    f = lens.f
    d_i = image_distance(f, d_o)
    rays: list[Ray] = []

    # 1. parallel in: u = 0
    rays.append(_trace_one(lens, d_o, h_o, 0.0, x_right, d_i,
                           "parallel ray", "parallel"))

    # 3. central: aimed at the lens centre (0, 0)
    rays.append(_trace_one(lens, d_o, h_o, -h_o / d_o, x_right, d_i,
                           "central ray", "central"))

    # 2. focal: aimed at F1 = (-f, 0).  Degenerate when d_o == f.
    if abs(d_o - f) > F_TOL:
        u_focal = -h_o / (d_o - f)
        rays.append(_trace_one(lens, d_o, h_o, u_focal, x_right, d_i,
                               "focal ray", "focal"))

    return rays


def ray_fan(lens: ThinLens, d_o: float, h_o: float, x_right: float,
            count: int = 9) -> list[Ray]:
    """A fan of rays from the object tip, spread evenly across the aperture.

    Visually this is the proof that the image point is not an artefact of
    choosing three convenient rays: every ray that leaves the object tip and
    gets through the glass arrives at the same place.
    """
    d_i = image_distance(lens.f, d_o)
    rays: list[Ray] = []
    if count < 2:
        return rays
    for i in range(count):
        frac = -1.0 + 2.0 * i / (count - 1)
        y_lens = frac * lens.aperture
        u = (y_lens - h_o) / d_o
        rays.append(_trace_one(lens, d_o, h_o, u, x_right, d_i,
                               "fan ray %d" % (i + 1), "fan"))
    return rays


def convergence_residual(lens: ThinLens, d_o: float, h_o: float,
                         count: int = 21) -> float:
    """Largest distance by which any fan ray misses the predicted image point.

    The thin-lens formula (1) and the per-ray slope law (4) are different
    computations, so this is an independent check rather than a restatement.
    For an ideal thin lens the two agree exactly, so any non-trivial residual
    here means a coding error.  Returned in cm.
    """
    d_i = image_distance(lens.f, d_o)
    if math.isinf(d_i):
        return 0.0
    h_i = magnification(lens.f, d_o) * h_o
    worst = 0.0
    for i in range(count):
        frac = -1.0 + 2.0 * i / (count - 1)
        y_lens = frac * lens.aperture
        u = (y_lens - h_o) / d_o
        u_out = lens.refract_slope(y_lens, u)
        y_at_image = y_lens + u_out * d_i
        worst = max(worst, abs(y_at_image - h_i))
    return worst


# ----------------------------------------------------------------------------
# Ray-transfer (ABCD) matrices -- an independent route to the same image
# ----------------------------------------------------------------------------
Matrix = tuple[float, float, float, float]   # (A, B, C, D)


def mat_translate(d: float) -> Matrix:
    """Free-space propagation over distance d."""
    return (1.0, d, 0.0, 1.0)


def mat_lens(f: float) -> Matrix:
    """Thin lens of focal length f."""
    return (1.0, 0.0, -1.0 / f, 1.0)


def mat_mul(m2: Matrix, m1: Matrix) -> Matrix:
    """m2 . m1 -- i.e. light meets m1 first."""
    a2, b2, c2, d2 = m2
    a1, b1, c1, d1 = m1
    return (a2 * a1 + b2 * c1,
            a2 * b1 + b2 * d1,
            c2 * a1 + d2 * c1,
            c2 * b1 + d2 * d1)


def abcd_system(f: float, d_o: float, s: float) -> Matrix:
    """Eq. (6): object plane -> lens -> a plane s beyond the lens."""
    return mat_mul(mat_translate(s), mat_mul(mat_lens(f), mat_translate(d_o)))


def abcd_image_distance(f: float, d_o: float) -> float:
    """Solve B(s) = 0 for s.

    B = d_o + s (1 - d_o/f).  All rays leaving one object point land on one
    image point exactly when B vanishes, which is the matrix definition of an
    image plane -- derived without ever writing down eq. (1).
    """
    k = 1.0 - d_o / f
    if abs(k) < F_TOL:
        return math.inf
    return -d_o / k


def abcd_magnification(f: float, d_o: float) -> float:
    """The A element evaluated at the image plane, which equals m."""
    s = abcd_image_distance(f, d_o)
    if math.isinf(s):
        return math.inf
    return abcd_system(f, d_o, s)[0]


def mat_determinant(m: Matrix) -> float:
    a, b, c, d = m
    return a * d - b * c


# ----------------------------------------------------------------------------
# A real lens made of glass: lensmaker's equation + exact Snell ray tracing
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class SphericalLens:
    """A real lens with two spherical surfaces and a finite thickness.

    Used for two things the ideal thin lens cannot show:
      * where the focal length actually comes from (glass index and curvature),
      * why a real lens does not focus perfectly (spherical aberration).
    """

    n: float = 1.52          # refractive index of the glass (crown glass)
    R1: float = 12.0         # front surface radius [cm]
    R2: float = -12.0        # back surface radius  [cm]
    t: float = 1.6           # centre thickness     [cm]
    aperture: float = 4.0    # half-height of the glass [cm]
    n_medium: float = 1.0    # index of the surrounding medium (air)

    def focal_length(self) -> float:
        """Eq. (7), thick-lens lensmaker's equation [cm]."""
        n = self.n / self.n_medium
        inv = (n - 1.0) * (1.0 / self.R1 - 1.0 / self.R2
                           + (n - 1.0) * self.t / (n * self.R1 * self.R2))
        if abs(inv) < F_TOL:
            return math.inf
        return 1.0 / inv

    def thin_focal_length(self) -> float:
        """Eq. (7) with t = 0 -- the thin-lens limit [cm]."""
        n = self.n / self.n_medium
        inv = (n - 1.0) * (1.0 / self.R1 - 1.0 / self.R2)
        if abs(inv) < F_TOL:
            return math.inf
        return 1.0 / inv

    def back_focal_distance(self) -> float:
        """Eq. (7): paraxial focus measured from the REAR vertex [cm]."""
        f = self.focal_length()
        if math.isinf(f):
            return math.inf
        n = self.n / self.n_medium
        return f * (1.0 - (n - 1.0) * self.t / (n * self.R1))

    def vertices(self) -> tuple[float, float]:
        """x of the front and rear vertices, centred on x = 0."""
        return (-self.t / 2.0, self.t / 2.0)

    def _sag(self, R: float, h: float) -> float:
        """How far a surface of radius R bulges out at height h [cm].

        Positive means the glass advances along the light's direction of
        travel, so a convex front surface and a convex rear surface both eat
        into the centre thickness.
        """
        if abs(h) > abs(R):
            return math.nan
        return math.copysign(abs(R) - math.sqrt(R * R - h * h), R)

    def edge_thickness(self, h: float | None = None) -> float:
        """Thickness of the glass at height h, h = aperture by default [cm].

        A real lens must have this greater than zero.  For a biconvex lens
        both surfaces curve inward as h grows, so a strongly curved lens that
        is too thin in the middle simply cannot be made as wide as asked --
        its two surfaces would cross before reaching the rim.
        """
        if h is None:
            h = self.aperture
        return self.t - self._sag(self.R1, h) + self._sag(self.R2, h)

    def max_aperture(self) -> float:
        """Largest half-height this glass can actually have [cm].

        Found by bisection on edge_thickness, which decreases with h for a
        converging lens.  The GUI clamps the aperture slider to this.
        """
        hi = min(abs(self.R1), abs(self.R2))
        if self.edge_thickness(hi * 0.999999) > 0.0:
            return hi * 0.999999
        lo = 0.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if self.edge_thickness(mid) > 0.0:
                lo = mid
            else:
                hi = mid
        return lo

    def is_makeable(self) -> bool:
        """True when the requested glass has a positive edge thickness."""
        e = self.edge_thickness()
        return (not math.isnan(e)) and e > 0.0

    def with_(self, **kw) -> "SphericalLens":
        return replace(self, **kw)


def _hit_sphere(px: float, py: float, dx: float, dy: float,
                x_vertex: float, R: float) -> tuple[float, float] | None:
    """Intersect a ray with a spherical surface; return the hit point.

    The surface's centre of curvature is at x_vertex + R.  For R > 0 the
    vertex is the LEFTmost point of that circle, so a rightward ray meets the
    nearer root; for R < 0 the vertex is the RIGHTmost point and the ray meets
    the farther root.
    """
    cx = x_vertex + R
    lx, ly = px - cx, py - 0.0
    b = lx * dx + ly * dy
    c = lx * lx + ly * ly - R * R
    disc = b * b - c
    if disc < 0.0:
        return None
    root = math.sqrt(disc)
    tt = -b - root if R > 0.0 else -b + root
    if tt <= 0.0:
        return None
    return (px + tt * dx, py + tt * dy)


def _refract(dx: float, dy: float, nx: float, ny: float,
             n1: float, n2: float) -> tuple[float, float] | None:
    """Eq. (8), vector Snell's law.  Returns None on total internal reflection.

    The normal is flipped if need be so that it faces the incoming ray.
    """
    if dx * nx + dy * ny > 0.0:
        nx, ny = -nx, -ny
    c1 = -(dx * nx + dy * ny)
    r = n1 / n2
    k = 1.0 - r * r * (1.0 - c1 * c1)
    if k < 0.0:
        return None
    c2 = math.sqrt(k)
    ox = r * dx + (r * c1 - c2) * nx
    oy = r * dy + (r * c1 - c2) * ny
    norm = math.hypot(ox, oy)
    return (ox / norm, oy / norm)


def trace_exact(lens: SphericalLens, h: float,
                x_start: float = -30.0) -> tuple[list[Point], float]:
    """Trace one ray, parallel to the axis at height h, through real glass.

    Returns the polyline and the x where the ray finally crosses the axis.
    No paraxial approximation is made anywhere: both surfaces use the full
    vector form of Snell's law, eq. (8).  The axis crossing therefore drifts
    with h, and that drift is spherical aberration.
    """
    xf, xb = lens.vertices()
    n_air, n_gl = lens.n_medium, lens.n

    px, py, dx, dy = x_start, h, 1.0, 0.0
    path: list[Point] = [(px, py)]

    hit = _hit_sphere(px, py, dx, dy, xf, lens.R1)
    if hit is None or abs(hit[1]) > lens.aperture:
        return path, math.nan
    px, py = hit
    path.append((px, py))
    nx, ny = (px - (xf + lens.R1)) / abs(lens.R1), py / abs(lens.R1)
    out = _refract(dx, dy, nx, ny, n_air, n_gl)
    if out is None:
        return path, math.nan
    dx, dy = out

    hit = _hit_sphere(px, py, dx, dy, xb, lens.R2)
    if hit is None or abs(hit[1]) > lens.aperture:
        return path, math.nan
    px, py = hit
    path.append((px, py))
    nx, ny = (px - (xb + lens.R2)) / abs(lens.R2), py / abs(lens.R2)
    out = _refract(dx, dy, nx, ny, n_gl, n_air)
    if out is None:
        return path, math.nan
    dx, dy = out

    if abs(dy) < 1.0e-15:
        return path, math.nan
    tt = -py / dy
    cross = px + tt * dx
    path.append((cross, 0.0))
    return path, cross


def spherical_aberration(lens: SphericalLens,
                         heights: list[float] | None = None
                         ) -> list[tuple[float, float]]:
    """(ray height, focus distance behind the rear vertex) for several heights.

    As the height shrinks the focus must approach the paraxial back focal
    distance from eq. (7).  That limit is the check: it ties exact refraction
    to the textbook formula, and shows the formula is the paraxial limit of
    real physics rather than an independent rule.
    """
    if heights is None:
        heights = [lens.aperture * k / 10.0 for k in range(1, 11)]
    _, xb = lens.vertices()
    out: list[tuple[float, float]] = []
    for h in heights:
        _, cross = trace_exact(lens, h)
        if not math.isnan(cross):
            out.append((h, cross - xb))
    return out


# ----------------------------------------------------------------------------
# Curves for the results screen
# ----------------------------------------------------------------------------
def conjugate_curve(f: float, d_o_values: list[float]
                    ) -> tuple[list[float], list[float], list[float]]:
    """(d_o, d_i, m) sampled over a range of object distances."""
    xs, di, ms = [], [], []
    for d in d_o_values:
        v = image_distance(f, d)
        if math.isinf(v) or abs(v) > 1.0e4:
            continue
        xs.append(d)
        di.append(v)
        ms.append(magnification(f, d))
    return xs, di, ms
