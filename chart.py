"""Draw the README chart from the saved results."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

INK, MUTED, BLUE, ORANGE, PALE = "#191919", "#666666", "#257de0", "#f47230", "#c9d3df"


def plain_axes(figure_size):
    figure, axes = plt.subplots(figsize=figure_size, dpi=200)
    axes.spines[["top", "right", "left"]].set_visible(False)
    axes.spines["bottom"].set_color("#cccccc")
    axes.tick_params(colors=MUTED, length=0)
    return figure, axes


if __name__ == "__main__":
    ratios = pd.read_csv("results/development_variants.csv")["information_ratio"]
    development = json.loads(Path("results/development.json").read_text())["tests"]
    later = json.loads(Path("results/locked_test.json").read_text())["information_ratio"]
    best, luck = development["best_information_ratio"], development["best_expected_from_luck"]

    figure, axes = plain_axes((9, 5))
    edges = np.arange(-0.55, 0.21, 0.05)
    counts, _, bars = axes.hist(ratios, bins=edges, color=PALE, rwidth=0.94)
    bars[np.digitize(best, edges) - 1].set_facecolor(BLUE)
    top = counts.max()
    axes.axvline(0, color=MUTED, linewidth=1)
    axes.text(0.008, top * 1.02, "Equal weight", color=MUTED, va="top")
    axes.axvline(luck, color=ORANGE, linewidth=2, linestyle=(0, (4, 2)))
    axes.text(luck - 0.012, top * 0.75, f"Best expected from\n256 tries with no skill\n{luck:.2f}", color=INK, va="top", ha="right")
    row = top * 1.17
    axes.plot([best, best], [counts[np.digitize(best, edges) - 1], row], color=BLUE, linewidth=1, linestyle=":")
    axes.annotate("", (later, row), (best, row), arrowprops=dict(arrowstyle="-|>", color=BLUE, linewidth=2, shrinkA=0, shrinkB=0))
    axes.plot(best, row, marker="o", markersize=9, color=BLUE)
    axes.text(best + 0.015, row, f"The winner,\n2008-2019: {best:.2f}", color=INK, va="center")
    axes.text(later - 0.015, row, f"The same strategy,\n2020-2026: {later:.2f}", color=INK, va="center", ha="right")
    axes.set_xlim(-0.57, 0.47)
    axes.set_ylim(0, top * 1.28)
    axes.set_yticks([])
    axes.set_xlabel("Information ratio: return over equal weight, per unit of risk (each bar counts variants)", color=MUTED)
    figure.suptitle("The best of 256 momentum strategies did worse than luck would predict", x=0.03, ha="left", fontsize=14, fontweight="bold", color=INK)
    figure.tight_layout()
    figure.savefig("results/verdict.png")
