# Lens Optics — Ray Tracing Through Converging and Diverging Lenses

Physics 102L simulation project. A live ray diagram you can drive with
sliders, backed by a physics core that is tested on its own.

PHYS102L · 2nd Term, 1st Semester, A.Y. 2026–2027 · BSIT 5925
Instructor: Kane Rock P. Pioco

Everything is in centimetres.

---

## Setup

Python 3.9 or newer, plus NumPy, Matplotlib and Tk. Tk is the one that
catches people out: it ships with Python itself, never from pip.

**On Windows, follow [WINDOWS_SETUP.md](WINDOWS_SETUP.md)** — it covers the
installer checkbox that decides whether the window opens at all, and the
errors you get if it was missed.

On Linux, Tk is a separate system package:

| System | Command |
|---|---|
| Arch / CachyOS | `sudo pacman -S tk` |
| Debian / Ubuntu | `sudo apt install python3-tk` |
| Fedora | `sudo dnf install python3-tkinter` |
| Windows / macOS | included with the python.org installer |

Then, from the project folder:

```bash
python3 -m venv .venv                       # py -m venv .venv  on Windows
source .venv/bin/activate                   # .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -c "import tkinter, numpy, matplotlib; print('ready')"
```

## Running it

```bash
python optics_simulation.py      # the four-screen application
python optics_validation.py      # the seven tests, in the terminal
python make_optics_figures.py    # all figures + report, no window needed
```

`make_optics_figures.py` needs no display at all, so it works even before Tk
is installed. It exits non-zero if any test fails.

The window sizes itself to your screen: the ray diagram takes whatever space
is left over, so a bigger window just means a bigger diagram, and on a short
screen the panels underneath scroll rather than losing their bottom rows.

---

## Files and what each one owns

| File | Responsibility |
|---|---|
| `optics_physics.py` | Every equation. The lens model, ray tracing, ABCD matrices, real-glass Snell tracing. **Imports no graphics.** |
| `optics_validation.py` | The seven tests and the report. The only place results are judged pass/fail. |
| `optics_figures.py` | The colour palette and every Matplotlib figure. **Imports no GUI toolkit**, so figures render with or without a window. |
| `optics_simulation.py` | The Tkinter window. Presentation only — it calculates nothing itself. |
| `make_optics_figures.py` | Renders all figures and the report headlessly. |
| `requirements.txt` | The two pip packages. Tk is not and cannot be in here. |
| `WINDOWS_SETUP.md` | Step-by-step setup for a Windows PC, with the errors. |
| `figures_optics/` | **Generated.** Everything in it comes from `make_optics_figures.py`; never edit by hand. |

The split matters: because `optics_physics.py` has no graphics in it, the
physics can be checked without ever opening a window, and because the
real/virtual, upright/inverted and enlarged/reduced wording is decided in
exactly one function (`classify`), the animation, the readouts and the test
suite cannot disagree about what the image is.

---

## The physics

Light travels left to right. The lens is at the origin. The object sits at
`x = -d_o`, the image at `x = +d_i`. A distance measured against the
direction of travel is negative — that single convention produces every minus
sign below.

| | Equation |
|---|---|
| Thin lens | `1/d_o + 1/d_i = 1/f` |
| solved | `d_i = d_o f / (d_o - f)` |
| Magnification | `m = -d_i/d_o = h_i/h_o` |
| One ray at height y | `u' = u - y/f` |
| Newton's form | `x_o x_i = f²`, measured from the focal points |
| Ray-transfer matrix | `M(s) = T(s) L(f) T(d_o)`; image where `B = 0`, there `A = m` |
| Lensmaker (thick) | `1/f = (n-1)[1/R₁ - 1/R₂ + (n-1)t/(nR₁R₂)]` |
| Back focal distance | `BFD = f[1 - (n-1)t/(nR₁)]` |
| Snell | `n₁ sin θ₁ = n₂ sin θ₂` |

`f > 0` converging, `f < 0` diverging. `d_i > 0` real image, `d_i < 0`
virtual. `m < 0` inverted.

**The whole animation is the fourth row.** Every ray on screen — the three
construction rays and every ray of the fan — is bent by `u' = u - y/f` and
nothing else. The famous behaviour of the principal rays is a consequence of
that line, not something hard-coded for appearance.

---

## Controls (Screen 2)

| Control | Range | What it changes |
|---|---|---|
| **Object distance `d_o`** | 1–80 cm | the main interactive variable |
| Focal length `\|f\|` | 4–30 cm | how strongly the lens bends light |
| Object height `h_o` | 0.3–3.4 cm | size of the object arrow |
| Lens type | converging / diverging | the sign of `f` |
| 3 principal rays | on/off | the textbook construction |
| Fan of extra rays | on/off | proof the image point is not an artefact of picking three convenient rays |
| Focal points | on/off | F and 2F marks |
| Screen at the image | on/off | where you could catch a real image |
| Sweep | — | animates `d_o` back and forth |
| Presets | — | Camera, Copier, Projector, Magnifier, Peephole |

---

## Demonstration script for the 15-minute presentation

The brief requires **at least two different conditions**. This covers five.

1. **Camera** preset (`d_o = 60`, `f = 12`). Small inverted real image close
   behind the lens. Point out the screen line: you could put film there.
2. **Projector** preset (`d_o = 16`). Same lens, object moved closer. The
   image is now far away and much bigger — still inverted, still real. One
   slider explains the difference between a camera and a projector.
3. **Drag `d_o` slowly down through 12 cm.** The image races off to the
   right, the readout goes to infinity, and at exactly `d_o = f` the diagram
   says *no image* — the rays leave parallel. Then it reappears on the left,
   the right way up.
4. **Magnifier** preset (`d_o = 7`). Now the rays leave still diverging. The
   dashed lines are the backward extensions your eye follows. Virtual,
   upright, enlarged — and the screen line is gone, because no light actually
   goes there.
5. **Peephole** preset (diverging lens). Whatever you do to `d_o`, the image
   stays virtual, upright and smaller. Switch back to converging to contrast.

Turn on **fan of extra rays** at any point: eleven rays spread across the
whole lens all land on the same spot.

Then open **Screen 4** and press *Run validation* live. Seven tests, under a
second.

---

## Validation results

`python3 optics_validation.py` — all seven pass.

| # | Test | What it compares | Result |
|---|---|---|---|
| 1 | Ray geometry vs lens equation | where the principal rays actually cross, vs `d_i`, `h_i` | worst miss 5.7×10⁻¹⁴ cm |
| 2 | Ray fan convergence | 41 rays per case, each bent individually | worst residual 1.8×10⁻¹⁵ cm |
| 3 | ABCD matrix method | image from `B = 0`, `m` from `A`, `det M = 1` | errors ≤ 2.2×10⁻¹⁶ |
| 4 | Newton's form | `x_o x_i` vs `f²`, 28 combinations | worst 7.9×10⁻¹⁶ relative |
| 5 | Textbook case table | all five converging regions + diverging | 9/9 match |
| 6 | Conjugate reciprocity | object placed where the image was | worst 1.8×10⁻¹⁶ relative |
| 7 | Real glass vs paraxial formula | exact Snell trace vs lensmaker's equation | see below |

Tests 1–6 agree to machine precision, and that is the *expected* answer: for
an ideal thin lens these are algebraic identities computed along genuinely
different routes, so anything else would mean a coding error.

**Test 7 is the one with a real numerical residual**, and it is the most
interesting:

- A near-axis ray (`h = 0.01 cm`) focuses **1.3×10⁻⁵ cm** from the paraxial
  back focal distance — so exact refraction reproduces the lensmaker's
  equation in the limit it claims to hold.
- The shortfall grows as **h^2.0016** (measured, not assumed) with
  **R² = 0.999987** inside the paraxial window.
- At the rim it reaches 2.45 cm. The formula degrading there is the paraxial
  approximation visibly running out at `h/R = 0.33` — which is why real
  camera lenses have more than one element.

---

## Assumptions and limitations

- The lens on Screen 2 is **thin**: light bends once, at a plane. Screen 4
  drops this and uses two real spherical surfaces with finite thickness.
- **Paraxial** on Screen 2. The construction rays are ideal; Screen 4 shows
  how wrong that gets off-axis.
- **One wavelength**, so no chromatic aberration.
- **No reflection loss** at the surfaces and no absorption in the glass; ray
  brightness is not modelled.
- Rays are traced in the **meridional plane** only (a 2-D slice).
- The vertical scale on Screen 2 is **exaggerated** relative to the
  horizontal, as in textbook ray diagrams; the canvas states the factor.
- A real lens cannot be made with arbitrary curvature and thickness. The
  model enforces positive edge thickness (`SphericalLens.is_makeable`), which
  rules out a wide lens that is too thin in the middle.

---

## Working on this together

Set up with [WINDOWS_SETUP.md](WINDOWS_SETUP.md) (Windows) or the Setup
section above (Linux, macOS). Then, before you push anything:

```bash
python optics_validation.py      # must print ALL TESTS PASSED
python make_optics_figures.py    # if you touched the physics or a figure
```

Three things to keep straight:

- **Never commit `.venv/`.** It is hundreds of megabytes, and it is built
  for one machine — your teammate's Windows PC cannot use a Linux one.
  `.gitignore` already excludes it.
- **`figures_optics/` is generated output**, but it is committed on
  purpose, because the written report cites those exact images. Regenerate
  it rather than editing a PNG, and commit the regenerated files.
- **Physics changes go in `optics_physics.py` only.** If a number on screen
  looks wrong, the fix is there and the proof is a test in
  `optics_validation.py` — not a tweak in the drawing code, which would
  make the picture and the report disagree.

## Also in this folder

`lenz_*.py`, `figures/` and `README_lenz_backup.md` are an earlier, complete
and fully validated simulation of **Lenz's Law**, kept as a backup. It works,
but the image it produces is harder to read at a glance, which is why this
project moved to lens optics. Run `python3 lenz_validation.py` to check it.
