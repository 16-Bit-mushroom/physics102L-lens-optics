#!/usr/bin/env python3
"""
make_report_figures.py
======================
Render the simulation's figures to PNG files for the written report, without
opening the GUI. Also writes the validation report as a text file.

Usage:  python3 make_report_figures.py [output_directory]
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")            # headless: no display or Tk required
from matplotlib.figure import Figure

import lenz_validation as validation
from lenz_figures import PANEL, build_equations_figure, build_results_figure


def main(outdir: Path) -> int:
    outdir.mkdir(parents=True, exist_ok=True)

    print("rendering equations figure ...")
    fig = build_equations_figure()
    fig.savefig(outdir / "screen3_equations.png", facecolor=PANEL, dpi=150)

    print("running validation (this takes a few seconds) ...")
    rep = validation.full_report()
    text, ok = validation.format_report(rep)

    print("rendering results figure ...")
    fig = Figure(figsize=(9.6, 7.0), dpi=100, facecolor=PANEL)
    build_results_figure(fig, rep)
    fig.savefig(outdir / "screen4_results.png", facecolor=PANEL, dpi=150)

    (outdir / "validation_report.txt").write_text(text + "\n", encoding="utf-8")

    print(f"\nwrote to {outdir}/")
    for p in sorted(outdir.iterdir()):
        print(f"  {p.name}  ({p.stat().st_size/1024:.0f} KB)")
    print(f"\nvalidation: {'ALL TESTS PASSED' if ok else 'SOME TESTS FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    sys.exit(main(target))
