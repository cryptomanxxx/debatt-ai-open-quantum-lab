"""Draw failure probability against error rate as the cover image for an article about QC-001.

Run from this folder:
    python figure.py
Computes exact values with model.py and writes research/article-images/qc-001-results.png. The text
is in Swedish, because articles on Debatt-AI are written in Swedish.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq

import model

plt.rcParams["font.family"] = "DejaVu Sans"  # ships with matplotlib, so the image is the same everywhere
OUTPUT = Path(__file__).resolve().parents[2] / "research" / "article-images" / "qc-001-results.png"
ROUNDS = 3
P_GRID = np.linspace(0, 0.12, 61)
INK, MUTED, GRID = "#191919", "#5c5c5c", "#e7e7e7"
SERIES = {  # name: (failure probability, colour, line style)
    "bare": (model.bare_flip, "#257de0", "-"),
    "vote": (model.vote_failure, "#f47230", "--"),
    "code": (model.optimal_failure, "#00b894", "-."),
}
LABELS = {"bare": "En ensam kvantbit", "vote": "Tre kvantbitar, omröstning på slutet",
          "code": "Tre kvantbitar med upprepade felmätningar"}
PANELS = {1: "Väntan stör lika mycket som operationer", 0.1: "Väntan stör en tiondel så mycket"}


def failure(name, p, eta):
    return SERIES[name][0](p, eta, ROUNDS, True)


def crossing(eta):
    """Error rate at which the code stops beating the unencoded qubit."""
    return brentq(lambda p: failure("code", p, eta) - failure("bare", p, eta), 0.01, 0.4, xtol=1e-12)


def draw():
    figure, panels = plt.subplots(1, 2, sharey=True, figsize=(12.6, 6.75), dpi=150, facecolor="white")
    figure.subplots_adjust(left=0.075, right=0.965, top=0.66, bottom=0.235, wspace=0.13)
    for axes, (eta, title) in zip(panels, PANELS.items()):
        for name, (_, colour, style) in SERIES.items():
            axes.plot(100 * P_GRID, [100 * failure(name, p, eta) for p in P_GRID], style, color=colour,
                      linewidth=2.4, label=LABELS[name])
        axes.set_title(title, loc="left", color=INK, fontsize=13, weight="bold", pad=10)
        axes.set_xlim(0, 12)
        axes.set_ylim(0, 50)
        axes.set_xticks(range(0, 13, 3), [f"{x} %" for x in range(0, 13, 3)])
        axes.set_yticks(range(0, 51, 10), [f"{y} %" for y in range(0, 51, 10)])
        axes.set_xlabel("Fel per operation", color=MUTED, fontsize=11)
        axes.tick_params(length=0, pad=7, labelsize=11, labelcolor=MUTED)
        axes.grid(axis="y", color=GRID, linewidth=1)
        axes.set_axisbelow(True)
        axes.spines[:].set_visible(False)
    panels[0].set_ylabel("Risk att den lagrade biten blir fel", color=MUTED, fontsize=11)
    p = crossing(0.1)
    y = 100 * failure("code", p, 0.1)
    panels[1].plot(100 * p, y, "o", markersize=9, color=INK, markeredgecolor="white", markeredgewidth=2)
    panels[1].annotate(f"Över {100 * p:.1f} % är felmätningarna\nsämre än en ensam kvantbit".replace(".", ","),
                       (100 * p, y), xytext=(100 * p - 0.4, y + 13), ha="right", color=INK, fontsize=11,
                       bbox={"facecolor": "white", "edgecolor": "none", "pad": 2},
                       arrowprops={"arrowstyle": "-", "color": MUTED})

    for text, y in (("felmätningar", 32.5), ("ensam", 24.0), ("omröstning", 12.0)):
        panels[1].text(12, y, text, ha="right", color=INK, fontsize=11)

    figure.text(0.04, 0.925, "QC-001  |  OPEN QUANTUM LAB", color=MUTED, fontsize=12, weight="bold")
    figure.text(0.04, 0.85, "Felmätningar lönar sig inte alltid", color=INK, fontsize=23, weight="bold")
    figure.legend(*panels[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.033, 0.82),
                  ncols=3, frameon=False, fontsize=11.5, labelcolor=INK, handlelength=2.4)
    figure.text(0.04, 0.085, "Simulerat, inte uppmätt på kvanthårdvara. Exakta värden för tre mätrundor, bara "
                "bitflippar, brus även vid start och avläsning.", color=MUTED, fontsize=10)
    figure.text(0.04, 0.045, "Felmätningarna tolkas av bästa möjliga avkodare. 50 % motsvarar slantsingling.",
                color=MUTED, fontsize=10)
    return figure


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    draw().savefig(OUTPUT)
