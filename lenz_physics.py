"""
lenz_physics.py
===============
Physics and computational model for the Lenz's Law simulation.

This module contains NO graphics code so that the physics can be verified
independently of the user interface (Project Guidelines, Stage 2:
"Ensure that the physics calculations are correct before incorporating
animations and interactive features").

Physical system
---------------
A bar magnet, treated as a point magnetic dipole of moment `mu` (A.m^2),
moves along the axis of a circular coil of `N` turns, radius `a` (m), and
total circuit resistance `R` (ohm).

    z  = axial position of the magnet measured from the coil centre (m)
         z < 0  -> magnet approaching from the left
         z = 0  -> magnet at the centre of the coil
         z > 0  -> magnet receding to the right
    v  = dz/dt = axial velocity of the magnet (m/s)

Governing equations
-------------------
Flux through one turn (exact, on-axis point dipole, by reciprocity with the
on-axis field of a current loop):

        Phi(z) = mu0 * mu * a^2 / (2 * (a^2 + z^2)^(3/2))                 (1)

Total flux linkage of the coil:

        lambda(z) = N * Phi(z) = mu * K(z),
        K(z) = N * mu0 * a^2 / (2 * (a^2 + z^2)^(3/2))                    (2)

Faraday-Lenz law (the minus sign IS Lenz's law):

        emf = -d(lambda)/dt = -mu * K'(z) * v                             (3)

Ohm's law:

        I = emf / R                                                       (4)

Induced coil dipole moment (sets the direction of the induced current):

        m_coil = N * I * pi * a^2   (along +z when positive)              (5)

Force exerted on the magnet by the induced current (reciprocity gives the
coil's own axial field at the magnet as B_coil = I * K(z), so F = mu dB/dz):

        F = mu * I * K'(z) = -(mu^2 / R) * K'(z)^2 * v                    (6)

Equation (6) is <= 0 whenever v > 0 and >= 0 whenever v < 0: the force always
OPPOSES the motion. This is Lenz's law expressed as a mechanical brake.

Energy bookkeeping:

        P_electrical = I^2 * R = (mu^2 / R) * K'(z)^2 * v^2 = -F * v      (7)

so the mechanical work done against the magnetic force is exactly equal to the
electrical energy dissipated -- energy is conserved.

Closed-form predictions used to validate the simulation
-------------------------------------------------------
The induced emf is largest when the magnet is half a coil-radius from the
centre, and the peak value is:

        z_peak = +/- a / 2                                                (8)
        emf_peak = (3/4) * (4/5)^(5/2) * mu0 * mu * N * v / a^2
                 ~= 0.429325 * mu0 * mu * N * v / a^2                     (9)

Equation (9) predicts emf_peak proportional to mu, to N and to v, and
inversely proportional to a^2.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

# ----------------------------------------------------------------------------
# Physical constants
# ----------------------------------------------------------------------------
MU0 = 4.0e-7 * math.pi          # permeability of free space, T.m/A

#: coefficient in eq. (9):  (3/4) * (4/5)^(5/2)
PEAK_COEFF = 0.75 * (4.0 / 5.0) ** 2.5


# ----------------------------------------------------------------------------
# The computational model
# ----------------------------------------------------------------------------
@dataclass
class CoilMagnet:
    """Parameters of the magnet + coil system, with all SI units stated."""

    mu: float = 0.50        # magnet dipole moment            [A.m^2]
    N: int = 200            # number of coil turns            [-]
    R: float = 10.0         # total circuit resistance        [ohm]
    a: float = 0.020        # coil radius                     [m]
    mass: float = 0.020     # magnet mass (coasting mode only)[kg]

    # -- coupling function K(z) and its derivative ---------------------------
    def K(self, z):
        """Flux linkage per unit dipole moment, eq. (2)  [Wb/(A.m^2)]."""
        z = np.asarray(z, dtype=float)
        return self.N * MU0 * self.a ** 2 / (2.0 * (self.a ** 2 + z ** 2) ** 1.5)

    def dKdz(self, z):
        """dK/dz  [Wb/(A.m^2.m)]."""
        z = np.asarray(z, dtype=float)
        return (-3.0 * self.N * MU0 * self.a ** 2 * z
                / (2.0 * (self.a ** 2 + z ** 2) ** 2.5))

    # -- fast scalar versions used by the time-integration hot loop ---------
    def _K(self, z: float) -> float:
        return self.N * MU0 * self.a * self.a / (2.0 * (self.a * self.a + z * z) ** 1.5)

    def _dKdz(self, z: float) -> float:
        return (-3.0 * self.N * MU0 * self.a * self.a * z
                / (2.0 * (self.a * self.a + z * z) ** 2.5))

    def _emf(self, z: float, v: float) -> float:
        return -self.mu * self._dKdz(z) * v

    # -- field quantities ----------------------------------------------------
    def flux(self, z):
        """Magnetic flux through ONE turn, eq. (1)  [Wb]."""
        return self.mu * self.K(z) / self.N

    def flux_linkage(self, z):
        """Total flux linkage lambda = N*Phi, eq. (2)  [Wb]."""
        return self.mu * self.K(z)

    def axial_field(self, z):
        """On-axis field of the magnet at the coil centre  [T]."""
        z = np.asarray(z, dtype=float)
        return MU0 * self.mu / (2.0 * math.pi * np.abs(z) ** 3 + 1e-30)

    # -- induced quantities --------------------------------------------------
    def emf(self, z, v):
        """Induced emf, eq. (3)  [V]."""
        return -self.mu * self.dKdz(z) * v

    def current(self, z, v):
        """Induced current, eq. (4)  [A]."""
        return self.emf(z, v) / self.R

    def coil_moment(self, z, v):
        """Induced dipole moment of the coil, eq. (5)  [A.m^2]."""
        return self.N * self.current(z, v) * math.pi * self.a ** 2

    def force_on_magnet(self, z, v):
        """Axial force on the magnet, eq. (6)  [N]. Always opposes v."""
        return -(self.mu ** 2 / self.R) * self.dKdz(z) ** 2 * v

    def power(self, z, v):
        """Electrical power dissipated, eq. (7)  [W]."""
        i = self.current(z, v)
        return i * i * self.R

    # -- closed-form predictions --------------------------------------------
    def z_peak(self) -> float:
        """Position of maximum |emf|, eq. (8)  [m]."""
        return self.a / 2.0

    def emf_peak(self, v: float) -> float:
        """Predicted peak |emf|, eq. (9)  [V]."""
        return PEAK_COEFF * MU0 * self.mu * self.N * abs(v) / self.a ** 2

    def with_(self, **kw) -> "CoilMagnet":
        """Return a copy with some parameters replaced."""
        return replace(self, **kw)


# ----------------------------------------------------------------------------
# The Lenz's Law result: which way does the induced current flow?
# ----------------------------------------------------------------------------
def induced_current_description(model: CoilMagnet, z: float, v: float,
                                tol: float = 1e-14) -> dict:
    """
    Resolve the DIRECTION of the induced current and its mechanical effect.

    This is the actual content of Lenz's law, so it is defined here beside the
    equations rather than inside the drawing code.

    Sign conventions
    ----------------
    * +z points to the right; the coil lies in the xy-plane at z = 0.
    * `model.mu` is the magnet's dipole moment measured along +z, so mu > 0
      means the magnet's north pole faces +z.
    * The coil's induced dipole moment is m_coil = N*I*pi*a^2 along +z.
      A dipole moment along +z has its NORTH pole on its +z face.
    * By the right-hand rule, a coil moment along +z corresponds to current
      flowing INTO the page at the top of the coil when the coil is viewed
      edge-on with +z to the right and +y upwards.

    Returned keys
    -------------
    current, coil_moment            signed values
    top_into_page                   True if current enters the page at the top
    left_face_pole, right_face_pole 'N' or 'S'
    near_face_pole                  the face the magnet is looking at
    magnet_facing_pole              the magnet pole looking at the coil
    interaction                     'repels', 'attracts' or 'none'
    motion                          'approaching', 'receding' or 'stationary'
    flux_trend                      'increasing', 'decreasing' or 'steady'
    """
    i = float(model.current(z, v))
    m_coil = float(model.coil_moment(z, v))

    if abs(i) <= tol or abs(v) <= tol:
        return {
            "current": i, "coil_moment": m_coil, "top_into_page": None,
            "left_face_pole": None, "right_face_pole": None,
            "near_face_pole": None, "magnet_facing_pole": None,
            "interaction": "none",
            "motion": "stationary" if abs(v) <= tol else "at the coil centre",
            "flux_trend": "steady",
        }

    # faces of the coil
    left_face = "N" if m_coil < 0 else "S"
    right_face = "N" if m_coil > 0 else "S"

    # which face the magnet looks at, and which of its own poles looks back
    if z < 0:                        # magnet on the left of the coil
        near_face = left_face
        magnet_face = "N" if model.mu > 0 else "S"
    else:                            # magnet on the right of the coil
        near_face = right_face
        magnet_face = "S" if model.mu > 0 else "N"

    # flux MAGNITUDE trend: d|lambda|/dt has the sign of K'(z)*v
    trend_sign = float(model.dKdz(z)) * v
    flux_trend = ("increasing" if trend_sign > tol
                  else "decreasing" if trend_sign < -tol else "steady")

    return {
        "current": i,
        "coil_moment": m_coil,
        "top_into_page": m_coil > 0,
        "left_face_pole": left_face,
        "right_face_pole": right_face,
        "near_face_pole": near_face,
        "magnet_facing_pole": magnet_face,
        "interaction": "repels" if near_face == magnet_face else "attracts",
        "motion": "approaching" if z * v < 0 else "receding",
        "flux_trend": flux_trend,
    }


# ----------------------------------------------------------------------------
# Time integration
# ----------------------------------------------------------------------------
MODE_DRIVEN = "driven"      # magnet dragged at constant velocity
MODE_COASTING = "coasting"  # magnet released; only the magnetic brake acts


class Run:
    """
    Stateful integrator for one pass of the magnet through the coil.

    The same object drives the on-screen animation and the headless validation
    runs, so there is exactly one implementation of the time stepping.

    State: z [m], v [m/s], t [s], heat [J] (cumulative I^2 R energy).
    """

    def __init__(self, model: CoilMagnet, mode: str = MODE_DRIVEN,
                 v0: float = 1.0, z0: float | None = None):
        self.model = model
        self.mode = mode
        self.v0 = float(v0)
        self.z0 = float(-6.0 * model.a) if z0 is None else float(z0)
        self.reset()

    def reset(self) -> None:
        self.t = 0.0
        self.z = self.z0
        self.v = self.v0
        self.heat = 0.0

    # -- derivatives of the state vector ------------------------------------
    def _deriv(self, z, v):
        m = self.model
        dz = v
        dk = m._dKdz(z)
        i = -m.mu * dk * v / m.R
        if self.mode == MODE_DRIVEN:
            dv = 0.0
        else:
            dv = -(m.mu * m.mu / m.R) * dk * dk * v / m.mass
        return dz, dv, i * i * m.R

    def step(self, dt: float) -> None:
        """Advance the state by dt using classical 4th-order Runge-Kutta."""
        z, v, h = self.z, self.v, self.heat

        k1 = self._deriv(z, v)
        k2 = self._deriv(z + 0.5 * dt * k1[0], v + 0.5 * dt * k1[1])
        k3 = self._deriv(z + 0.5 * dt * k2[0], v + 0.5 * dt * k2[1])
        k4 = self._deriv(z + dt * k3[0], v + dt * k3[1])

        self.z = z + dt / 6.0 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        self.v = v + dt / 6.0 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        self.heat = h + dt / 6.0 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        self.t += dt

    # -- instantaneous readings ---------------------------------------------
    def readings(self) -> dict:
        m, z, v = self.model, self.z, self.v
        emf = float(m.emf(z, v))
        return {
            "t": self.t,
            "z": z,
            "v": v,
            "flux": float(m.flux(z)),
            "linkage": float(m.flux_linkage(z)),
            "dlinkage_dt": -emf,                 # because emf = -d(lambda)/dt
            "emf": emf,
            "current": float(m.current(z, v)),
            "coil_moment": float(m.coil_moment(z, v)),
            "force": float(m.force_on_magnet(z, v)),
            "power": float(m.power(z, v)),
            "heat": self.heat,
            "ke": 0.5 * m.mass * v * v,
        }

    def _model_emf(self) -> float:
        """Fast scalar emf at the current state."""
        return self.model._emf(self.z, self.v)

    def kinetic_energy(self) -> float:
        return 0.5 * self.model.mass * self.v ** 2


def integrate(model: CoilMagnet, mode: str, v0: float,
              z0: float | None = None, z_end: float | None = None,
              dt: float = 2.0e-5, max_steps: int = 4_000_000,
              record: bool = True) -> dict:
    """
    Run one full pass of the magnet through the coil.

    Stops when the magnet reaches `z_end` (default +6 coil radii) or, in
    coasting mode, when it is effectively at rest.

    With ``record=True`` the full time series is returned as numpy arrays.
    With ``record=False`` only the peak |emf| and the final state are tracked,
    which is much faster and is what the parameter sweeps need.
    """
    run = Run(model, mode=mode, v0=v0, z0=z0)
    z_end = 6.0 * model.a if z_end is None else z_end

    t, z, v, lam, emf, cur, frc, pwr, heat = ([] for _ in range(9))
    peak_emf = 0.0
    peak_z = run.z

    for _ in range(max_steps):
        e = run._model_emf()
        if abs(e) > abs(peak_emf):
            peak_emf, peak_z = e, run.z

        if record:
            r = run.readings()
            t.append(r["t"]); z.append(r["z"]); v.append(r["v"])
            lam.append(r["linkage"]); emf.append(r["emf"]); cur.append(r["current"])
            frc.append(r["force"]); pwr.append(r["power"]); heat.append(r["heat"])

        if run.z >= z_end:
            break
        if mode == MODE_COASTING and run.v <= 1e-9:
            break
        run.step(dt)

    return {
        "t": np.array(t), "z": np.array(z), "v": np.array(v),
        "linkage": np.array(lam), "emf": np.array(emf),
        "current": np.array(cur), "force": np.array(frc),
        "power": np.array(pwr), "heat": np.array(heat),
        "peak_emf": peak_emf, "peak_z": peak_z,
        "run": run,
    }
