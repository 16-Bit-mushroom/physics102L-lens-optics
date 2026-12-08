#!/usr/bin/env python3
"""
Render every figure and the validation report without opening a window.

    python3 make_optics_figures.py

Writes into figures_optics/ :

    screen2_conditions.png   the six cases, for the storyboard and report
    screen3_equations.png    the equations from Screen 3
    screen4_results.png      the four result panels from Screen 4
    validation_report.txt    the full text report

Uses the Agg backend, so it needs no display and no Tk.  Exit status is 0
only if all seven validation tests pass.
"""

import os
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure

import optics_figures as of
import optics_validation as validation

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "figures_optics")


def main() -> int:
    os.makedirs(OUT, exist_ok=True)

    rep = validation.full_report()
    text, passed = validation.format_report(rep)

    path = os.path.join(OUT, "validation_report.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    print("wrote", path)

    fig = of.build_conditions_figure()
    path = os.path.join(OUT, "screen2_conditions.png")
    fig.savefig(path, facecolor=of.PANEL, dpi=110)
    print("wrote", path)

    fig = of.build_equations_figure()
    path = os.path.join(OUT, "screen3_equations.png")
    fig.savefig(path, facecolor=of.PANEL, dpi=110)
    print("wrote", path)

    fig = Figure(figsize=(12.0, 8.0), dpi=100, facecolor=of.PANEL)
    of.build_results_figure(fig, rep)
    path = os.path.join(OUT, "screen4_results.png")
    fig.savefig(path, facecolor=of.PANEL, dpi=110)
    print("wrote", path)

    print()
    print("validation:", "ALL 7 TESTS PASSED" if passed else "FAILURES -- see report")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
