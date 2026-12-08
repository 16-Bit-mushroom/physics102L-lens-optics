# Lenz's Law — Interactive Digital Simulation

Physics 102L Performance Assessment Task · *Visualizing Physics Through Code*
Role: Multimedia Developer · Platform: Python 3 + Tkinter + Matplotlib + NumPy

An interactive simulation of a bar magnet moving along the axis of a coil,
showing **the direction of the induced current** and why it always opposes the
change that produced it.

---

## 1. Setup

Python 3.9+ with NumPy and Matplotlib, plus the Tk toolkit for the GUI.

| System | Command |
|---|---|
| Arch / CachyOS | `sudo pacman -S tk` |
| Ubuntu / Debian | `sudo apt install python3-tk` |
| Fedora | `sudo dnf install python3-tkinter` |
| Windows / macOS | Tk ships with the python.org installer — nothing to do |

Then: `pip install numpy matplotlib`

Check it worked:

```bash
python3 -c "import tkinter, numpy, matplotlib; print('ready')"
```

## 2. Running

```bash
python3 lenz_simulation.py      # the interactive simulation (4 screens)
python3 lenz_validation.py      # physics tests, prints a report, exit code 0 = all passed
python3 make_report_figures.py  # writes figures/ for the written report (no GUI needed)
```

## 3. Files

| File | Responsibility |
|---|---|
| `lenz_physics.py` | Constants, equations, the `CoilMagnet` model, RK4 integrator, and the Lenz direction rule. **No graphics** — the physics can be checked on its own. |
| `lenz_validation.py` | The five tests of Stage 5, and the text report. |
| `lenz_figures.py` | Colour palette and Matplotlib figures. **No GUI toolkit** — renders headlessly too. |
| `lenz_simulation.py` | The Tkinter window: 4 screens, animation canvas, controls. Presentation only. |
| `make_report_figures.py` | Renders the figures and the report to `figures/` without opening a window. |

The physics is written once, in `lenz_physics.py`, and everything else imports
it. The sign conventions that decide the current's direction live in
`induced_current_description()` there, so the animation and the tests cannot
disagree with each other.

## 4. The physics

With the magnet treated as a point dipole of moment `mu` on the axis of an
`N`-turn coil of radius `a`, at axial position `z`:

```
  Phi(z)   = mu0*mu*a^2 / (2*(a^2+z^2)^(3/2))      flux through one turn
  lambda   = N*Phi = mu*K(z)                        flux linkage
  emf      = -d(lambda)/dt = -mu*K'(z)*v            Faraday–Lenz  (minus sign = Lenz)
  I        = emf / R                                sign of I = direction of current
  F        = -(mu^2/R) * K'(z)^2 * v                force on magnet, always opposes v
  P        = I^2*R = -F*v                           energy conservation
```

Closed-form check used for validation:

```
  peak |emf| = (3/4)*(4/5)^(5/2) * mu0*mu*N*v / a^2     at  z = ±a/2
             ≈ 0.429325 * mu0*mu*N*v / a^2
```

## 5. Controls (Screen 2)

| Control | Effect |
|---|---|
| Motion: driven / coasting | Constant speed, or released so the magnetic brake slows it |
| Direction of travel | Left→Right or Right→Left |
| **Magnet orientation** | N-pole leading or S-pole leading — **reverses the induced current** |
| magnet speed `v` | Changes the emf in direct proportion |
| magnet strength `mu` | Changes the emf in direct proportion |
| coil turns `N` | Changes the emf in direct proportion |
| resistance `R` | Changes the current and the braking force, not the emf |
| coil radius `a` | emf falls as 1/a² |
| magnet mass | Only matters in coasting mode |
| slow motion | The real event lasts ~0.2 s; default playback is 50× slower |

## 6. Demonstration script for the presentation

The task requires **at least two different conditions**. Suggested run order:

1. **Baseline.** Defaults, driven, N-leading, left→right. Point out: the emf is
   zero exactly as the magnet reaches the coil centre, and the current reverses
   as it passes through. Two peaks of opposite sign.
2. **Double the speed** (1.0 → 2.0 m/s). The peak emf doubles — read it off the
   graph and compare with the predicted value shown under the readouts.
3. **Flip the magnet** (N-leading → S-leading). The whole emf trace inverts and
   the ⊗/⊙ current symbols swap, *but the force arrow does not change
   direction* — because F depends on mu². This is the clearest single
   demonstration that Lenz's law fixes direction, not magnitude.
4. **Coasting mode** with `N = 600`, `R = 2 Ω`. The magnet visibly slows as it
   crosses the coil; the energy readout shows the kinetic energy lost appearing
   as heat in the resistance.
5. **Screen 4 → Run validation.** Show the measured points lying on the
   theoretical line and the energy balance closing to ~0 %.

## 7. Validation results

`python3 lenz_validation.py` — all five tests pass:

| Test | What it checks | Result |
|---|---|---|
| 1 | Numerical d(lambda)/dt of the simulated flux vs. the model's emf | max error 0.000025 % |
| 2 | Peak emf vs. speed, and vs. turns, against the closed form | max error 0.0001 %, R² = 1.0000000 |
| 3 | emf = 0 at the centre; emf reverses; force always opposes v | pass |
| 4 | Coasting: kinetic energy lost = electrical energy dissipated | 7.404355 mJ vs 7.404355 mJ, 0.000000 % |
| 5 | Current direction for all 8 orientation × direction × phase cases | pass |

## 8. Assumptions and limitations

* The bar magnet is modelled as a **point dipole**. This is the only physical
  approximation; it is accurate while the magnet is not much shorter than its
  distance from the coil, and it is exact on the axis in the far field.
* Motion is **strictly along the coil axis**. Off-axis motion and tilt are not
  modelled.
* The coil is a **single circular loop of N turns at one position** — the
  physical length of the winding is ignored.
* **Self-inductance of the coil is neglected**, so the current is taken as
  `emf/R` instantaneously. This is valid while `L/R` is much shorter than the
  time the magnet takes to cross the coil, which holds for the default values.
* The resistance is constant — no heating of the wire.
* No eddy currents in any surrounding conductor, and no iron core.
