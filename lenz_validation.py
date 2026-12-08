"""
lenz_validation.py
==================
Testing and validation of the Lenz's Law computational model
(Project Guidelines, Stage 5: Functionality / Physics Accuracy testing;
Report section 8: Comparison of Theory and Simulation).

Each function returns plain data so that the results can be drawn by the GUI
(Screen 4) and also printed headlessly for the written report.

Run `python3 lenz_validation.py` to print the full validation report.
"""

from __future__ import annotations

import numpy as np

from lenz_physics import (MU0, CoilMagnet, MODE_COASTING, MODE_DRIVEN,
                          induced_current_description, integrate)


# ---------------------------------------------------------------------------
# Test 1 -- Faraday's law: is emf really the negative time-derivative of flux?
# ---------------------------------------------------------------------------
def test_faraday_consistency(model: CoilMagnet, v: float = 1.0) -> dict:
    """
    Differentiate the SIMULATED flux-linkage time series numerically and
    compare it with the emf the model reports.

    This is an independent check: the time series comes from the integrator,
    the derivative from finite differences, the emf from eq. (3).
    """
    dt = model.a / (v * 3137.0)
    out = integrate(model, MODE_DRIVEN, v, dt=dt)
    t, lam, emf = out["t"], out["linkage"], out["emf"]

    # central differences on the interior points
    dlam_dt = (lam[2:] - lam[:-2]) / (t[2:] - t[:-2])
    emf_numeric = -dlam_dt
    emf_model = emf[1:-1]

    peak = np.max(np.abs(emf_model))
    mask = np.abs(emf_model) > 0.01 * peak          # ignore near-zero region
    rel_err = np.abs(emf_numeric[mask] - emf_model[mask]) / np.abs(emf_model[mask])

    return {
        "max_rel_error_pct": float(np.max(rel_err) * 100.0),
        "mean_rel_error_pct": float(np.mean(rel_err) * 100.0),
        "n_points": int(mask.sum()),
        "t": t, "linkage": lam, "emf": emf,
    }


# ---------------------------------------------------------------------------
# Test 2 -- peak emf against the closed-form prediction, eq. (9)
# ---------------------------------------------------------------------------
def sweep_peak_emf(model: CoilMagnet, parameter: str, values) -> dict:
    """
    For each value of `parameter` ('v', 'N', 'mu' or 'a'), run a full pass and
    record the simulated peak |emf|, the theoretical peak from eq. (9), and the
    position at which the peak occurred.

    The timestep is deliberately chosen so that the sampled positions do NOT
    land exactly on z = a/2; the residual error therefore reflects real
    discretisation error rather than a coincidence of the grid.

    Also reports the proportionality constant peak_emf / value, which eq. (9)
    predicts to be CONSTANT for the parameters 'v', 'N' and 'mu'. A constant
    ratio is a statement about the physics, not merely about the arithmetic.
    """
    values = list(values)
    sim_peak, theory_peak, z_at_peak, z_theory = [], [], [], []

    for val in values:
        if parameter == "v":
            m, v = model, float(val)
        else:
            m, v = model.with_(**{parameter: val}), 1.0

        dt = m.a / (v * 1237.0)          # off-grid on purpose (see docstring)
        out = integrate(m, MODE_DRIVEN, v, dt=dt, record=False)

        sim_peak.append(abs(out["peak_emf"]))
        z_at_peak.append(out["peak_z"])
        theory_peak.append(float(m.emf_peak(v)))
        z_theory.append(float(m.z_peak()))

    sim = np.array(sim_peak)
    thy = np.array(theory_peak)
    vals = np.array(values, dtype=float)
    ratio = sim / vals                   # constant if peak_emf is proportional

    # least-squares fit through the origin, and its coefficient of determination
    slope = float(np.sum(vals * sim) / np.sum(vals * vals))
    resid = sim - slope * vals
    ss_tot = float(np.sum((sim - sim.mean()) ** 2))
    r2 = 1.0 - float(np.sum(resid ** 2)) / ss_tot if ss_tot > 0 else 1.0

    return {
        "parameter": parameter,
        "values": vals,
        "sim_peak": sim,
        "theory_peak": thy,
        "error_pct": (sim - thy) / thy * 100.0,
        "z_at_peak": np.array(z_at_peak),
        "z_theory": np.array(z_theory),
        "max_abs_error_pct": float(np.max(np.abs((sim - thy) / thy * 100.0))),
        "ratio": ratio,
        "ratio_spread_pct": float((ratio.max() - ratio.min()) / ratio.mean() * 100.0),
        "fit_slope": slope,
        "fit_r2": r2,
    }


# ---------------------------------------------------------------------------
# Test 3 -- sign behaviour: Lenz's law qualitative predictions
# ---------------------------------------------------------------------------
def test_sign_behaviour(model: CoilMagnet, v: float = 1.0) -> dict:
    """
    Check the three qualitative signatures of Lenz's law:
      (a) emf = 0 exactly at the coil centre (flux is stationary there),
      (b) emf reverses sign as the magnet passes through,
      (c) the force on the magnet always opposes its velocity.
    """
    z = np.linspace(-6 * model.a, 6 * model.a, 20001)

    emf_pos_v = model.emf(z, v)
    force_pos_v = model.force_on_magnet(z, v)
    force_neg_v = model.force_on_magnet(z, -v)

    centre = float(model.emf(0.0, v))
    before = float(model.emf(-model.a / 2, v))
    after = float(model.emf(+model.a / 2, v))

    return {
        "emf_at_centre": centre,
        "emf_before_centre": before,
        "emf_after_centre": after,
        "sign_reverses": bool(before * after < 0.0),
        "force_opposes_positive_v": bool(np.all(force_pos_v <= 1e-18)),
        "force_opposes_negative_v": bool(np.all(force_neg_v >= -1e-18)),
        "z": z, "emf": emf_pos_v,
    }


# ---------------------------------------------------------------------------
# Test 4 -- energy conservation in coasting mode
# ---------------------------------------------------------------------------
def test_energy_balance(model: CoilMagnet, v0: float = 1.0) -> dict:
    """
    Release the magnet with kinetic energy KE0 and let only the magnetic brake
    act. The kinetic energy lost must equal the electrical energy dissipated,
    eq. (7).
    """
    dt = model.a / (v0 * 2411.0)
    out = integrate(model, MODE_COASTING, v0, dt=dt)
    run = out["run"]

    ke0 = 0.5 * model.mass * v0 ** 2
    ke1 = 0.5 * model.mass * run.v ** 2
    lost = ke0 - ke1
    heat = run.heat

    return {
        "ke_initial": ke0,
        "ke_final": ke1,
        "ke_lost": lost,
        "heat_dissipated": heat,
        "error_pct": float(abs(heat - lost) / lost * 100.0) if lost > 0 else 0.0,
        "v_initial": v0,
        "v_final": float(run.v),
        "fraction_lost_pct": float(lost / ke0 * 100.0),
        "t": out["t"], "z": out["z"], "v": out["v"],
        "heat_series": out["heat"],
    }


# ---------------------------------------------------------------------------
# Test 5 -- direction of the induced current (the project's core claim)
# ---------------------------------------------------------------------------
def test_current_direction(model: CoilMagnet, speed: float = 1.0) -> dict:
    """
    Enumerate every combination of magnet orientation and direction of travel,
    on both sides of the coil, and check the Lenz predictions:

      * approaching  -> the coil REPELS the magnet (flux magnitude rising)
      * receding     -> the coil ATTRACTS the magnet (flux magnitude falling)
      * the force always opposes the velocity
      * reversing the magnet's poles reverses the current but NOT the force
        (because F depends on mu^2)
    """
    rows = []
    all_ok = True
    flip_ok = True

    for orient, orient_name in ((+1, "N leading"), (-1, "S leading")):
        for travel, travel_name in ((+1, "L to R"), (-1, "R to L")):
            # mu measured along +z flips with orientation AND with travel,
            # because "leading" is defined relative to the motion.
            mu_z = abs(model.mu) * orient * travel
            v = speed * travel
            m = model.with_(mu=mu_z)

            for phase in ("approaching", "receding"):
                # approaching: magnet is behind the coil along its path
                z = (-travel if phase == "approaching" else travel) * model.a / 2
                d = induced_current_description(m, z, v)
                f = float(m.force_on_magnet(z, v))

                expect = "repels" if phase == "approaching" else "attracts"
                ok = (d["interaction"] == expect
                      and d["motion"] == phase
                      and f * v < 0.0
                      and d["flux_trend"] == ("increasing" if phase == "approaching"
                                              else "decreasing"))
                all_ok &= ok

                # flipping the poles: current reverses, force does not
                m_flip = model.with_(mu=-mu_z)
                d_flip = induced_current_description(m_flip, z, v)
                f_flip = float(m_flip.force_on_magnet(z, v))
                flip_ok &= (abs(d_flip["current"] + d["current"]) < 1e-18
                            and abs(f_flip - f) < 1e-18)

                rows.append({
                    "orientation": orient_name,
                    "travel": travel_name,
                    "phase": phase,
                    "current_mA": d["current"] * 1e3,
                    "top": "into page" if d["top_into_page"] else "out of page",
                    "near_face": d["near_face_pole"],
                    "magnet_face": d["magnet_facing_pole"],
                    "interaction": d["interaction"],
                    "flux": d["flux_trend"],
                    "force_mN": f * 1e3,
                    "ok": ok,
                })

    return {"rows": rows, "all_ok": bool(all_ok), "flip_ok": bool(flip_ok)}


# ---------------------------------------------------------------------------
# Convenience: run everything with the default demonstration settings
# ---------------------------------------------------------------------------
DEFAULT_MODEL = CoilMagnet(mu=0.50, N=200, R=10.0, a=0.020, mass=0.020)
BRAKE_MODEL = CoilMagnet(mu=1.00, N=600, R=2.0, a=0.020, mass=0.020)


def full_report(model: CoilMagnet | None = None) -> dict:
    model = DEFAULT_MODEL if model is None else model
    return {
        "model": model,
        "faraday": test_faraday_consistency(model, v=1.0),
        "sweep_v": sweep_peak_emf(model, "v", [0.25, 0.50, 1.00, 1.50, 2.00, 2.50, 3.00]),
        "sweep_N": sweep_peak_emf(model, "N", [50, 100, 200, 400, 600, 800]),
        "signs": test_sign_behaviour(model, v=1.0),
        "energy": test_energy_balance(BRAKE_MODEL, v0=1.0),
        "direction": test_current_direction(model, speed=1.0),
    }


# ---------------------------------------------------------------------------
# Text report -- shown on Screen 4 of the app and printed by __main__
# ---------------------------------------------------------------------------
def format_report(rep: dict) -> tuple[str, bool]:
    """Render the validation results as plain text. Returns (text, all_passed)."""
    m = rep["model"]
    ok = True
    lines: list[str] = []
    out = lines.append
    rule = "-" * 76

    out(rule)
    out("LENZ'S LAW SIMULATION -- PHYSICS VALIDATION REPORT")
    out(rule)
    out(f"Model: mu = {m.mu} A.m^2,  N = {m.N} turns,  R = {m.R} ohm,  "
        f"a = {m.a*100:.1f} cm,  mass = {m.mass*1000:.0f} g")
    out(f"mu0 = {MU0:.6e} T.m/A")
    out("")

    # -- Test 1 -------------------------------------------------------------
    f = rep["faraday"]
    out("TEST 1  Faraday's law:  emf = -d(lambda)/dt")
    out("        The flux-linkage time series produced by the integrator is")
    out("        differentiated numerically (central differences) and compared")
    out("        with the emf the model computes from eq. (3).")
    out(f"        points compared     : {f['n_points']}")
    out(f"        mean relative error : {f['mean_rel_error_pct']:.6f} %")
    out(f"        max  relative error : {f['max_rel_error_pct']:.6f} %")
    passed = f["max_rel_error_pct"] < 0.1
    ok &= passed
    out(f"        RESULT              : {'PASS' if passed else 'FAIL'}  (criterion < 0.1 %)")
    out("")

    # -- Test 2 -------------------------------------------------------------
    for key, label, unit in (("sweep_v", "magnet velocity v", "m/s"),
                             ("sweep_N", "number of turns N", "turns")):
        s = rep[key]
        out(f"TEST 2  Peak emf vs {label}  (theory: eq. 9)")
        out(f"        {'value':>10} {'simulated':>13} {'theory':>13} "
            f"{'error':>9} {'z_peak':>9} {'peak/value':>12}")
        out(f"        {'[' + unit + ']':>10} {'[mV]':>13} {'[mV]':>13} "
            f"{'[%]':>9} {'[cm]':>9} {'[mV per 1]':>12}")
        for val_, sp, tp, er, zp, rt in zip(s["values"], s["sim_peak"],
                                            s["theory_peak"], s["error_pct"],
                                            s["z_at_peak"], s["ratio"]):
            out(f"        {val_:10.2f} {sp*1e3:13.4f} {tp*1e3:13.4f} "
                f"{er:9.4f} {zp*100:9.4f} {rt*1e3:12.5f}")
        out(f"        theoretical z_peak = a/2 = {m.a/2*100:.3f} cm")
        out(f"        proportionality: ratio spread = {s['ratio_spread_pct']:.4f} %, "
            f"fit R^2 = {s['fit_r2']:.8f}")
        passed = (s["max_abs_error_pct"] < 0.5
                  and s["ratio_spread_pct"] < 0.5 and s["fit_r2"] > 0.9999)
        ok &= passed
        out(f"        RESULT              : {'PASS' if passed else 'FAIL'}"
            f"  (max error {s['max_abs_error_pct']:.4f} %, criterion < 0.5 %)")
        out("")

    # -- Test 3 -------------------------------------------------------------
    g = rep["signs"]
    out("TEST 3  Lenz's law sign behaviour")
    out(f"        emf at z = -a/2     : {g['emf_before_centre']*1e3:+.4f} mV")
    out(f"        emf at z =  0       : {g['emf_at_centre']*1e3:+.4f} mV  (must be 0)")
    out(f"        emf at z = +a/2     : {g['emf_after_centre']*1e3:+.4f} mV")
    out(f"        emf reverses sign   : {g['sign_reverses']}")
    out(f"        F opposes v > 0     : {g['force_opposes_positive_v']}")
    out(f"        F opposes v < 0     : {g['force_opposes_negative_v']}")
    passed = (g["sign_reverses"] and abs(g["emf_at_centre"]) < 1e-15
              and g["force_opposes_positive_v"] and g["force_opposes_negative_v"])
    ok &= passed
    out(f"        RESULT              : {'PASS' if passed else 'FAIL'}")
    out("")

    # -- Test 4 -------------------------------------------------------------
    e = rep["energy"]
    out("TEST 4  Energy conservation (coasting magnet, magnetic braking)")
    out(f"        model: mu = {BRAKE_MODEL.mu} A.m^2, N = {BRAKE_MODEL.N}, "
        f"R = {BRAKE_MODEL.R} ohm, mass = {BRAKE_MODEL.mass*1000:.0f} g")
    out(f"        initial speed       : {e['v_initial']:.4f} m/s")
    out(f"        final speed         : {e['v_final']:.4f} m/s")
    out(f"        kinetic energy lost : {e['ke_lost']*1e3:.6f} mJ")
    out(f"        electrical energy   : {e['heat_dissipated']*1e3:.6f} mJ")
    out(f"        discrepancy         : {e['error_pct']:.6f} %")
    out(f"        fraction of KE lost : {e['fraction_lost_pct']:.2f} %")
    passed = e["error_pct"] < 0.1
    ok &= passed
    out(f"        RESULT              : {'PASS' if passed else 'FAIL'}  (criterion < 0.1 %)")
    out("")

    # -- Test 5 -------------------------------------------------------------
    d = rep["direction"]
    out("TEST 5  Direction of the induced current (Lenz's law)")
    out(f"        {'magnet':<11}{'travel':<9}{'phase':<13}{'I':>10}  "
        f"{'top of coil':<12}{'coil':<6}{'magnet':<8}{'effect':<10}{'flux':<11}{'F':>10}")
    out(f"        {'':<11}{'':<9}{'':<13}{'[mA]':>10}  "
        f"{'':<12}{'face':<6}{'face':<8}{'':<10}{'':<11}{'[mN]':>10}")
    for r in d["rows"]:
        out(f"        {r['orientation']:<11}{r['travel']:<9}{r['phase']:<13}"
            f"{r['current_mA']:>10.4f}  {r['top']:<12}{r['near_face']:<6}"
            f"{r['magnet_face']:<8}{r['interaction']:<10}{r['flux']:<11}"
            f"{r['force_mN']:>10.5f}")
    out("        Expected: approaching -> repels,  receding -> attracts,")
    out("        and the force opposes the velocity in every row.")
    out(f"        all rows as predicted        : {d['all_ok']}")
    out(f"        flipping poles reverses I,")
    out(f"        leaves F unchanged (F ~ mu^2) : {d['flip_ok']}")
    passed = d["all_ok"] and d["flip_ok"]
    ok &= passed
    out(f"        RESULT              : {'PASS' if passed else 'FAIL'}")
    out("")

    out(rule)
    out(f"OVERALL: {'ALL TESTS PASSED' if ok else 'SOME TESTS FAILED'}")
    out(rule)
    return "\n".join(lines), ok


if __name__ == "__main__":
    import sys
    text, passed = format_report(full_report())
    print(text)
    sys.exit(0 if passed else 1)
