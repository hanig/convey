#!/usr/bin/env python3
"""Rebuild Figure 1 from eight synthetic ceramic tiles; run from this checkout."""

import os
from pathlib import Path
from statistics import mean
import sys

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/convey-figure/scripts"))
from arc_style import ACCENT, ARC_PALETTE, ARC_PASTELS, GREY_DARK, META_GREY, apply_nature_style, closed_box, panel_letter
from export_figure import FigureBindings, export_figure

# Each tile contributes one water-uptake reading (%) and one bend-strength reading (MPa).
GROUPS = (
    ("Fast", GREY_DARK, "s", ((3.2, 33), (3.6, 34), (3.8, 36), (4.2, 37))),
    ("Slow", ACCENT, "o", ((2.1, 39), (2.4, 41), (2.6, 43), (2.9, 45))),
)


def row(panel, series, record, item, quantity, value, unit="", note=""):
    return dict(panel=panel, series=series, record=record, item=item,
                quantity=quantity, value=value, unit=unit, note=note)


def workflow(ax):
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.set_axis_off()
    for y, label, color in ((.80, "Cure tiles", "sky"), (.50, "Measure water uptake", "sage"),
                            (.20, "Test bend strength", "lilac")):
        ax.add_patch(FancyBboxPatch((.035, y - .075), .93, .15,
                                   boxstyle="round,pad=0.02", fc=ARC_PASTELS[color], ec="none"))
        ax.text(.50, y, label, ha="center", va="center")
    for y in (.65, .35):
        ax.annotate("", xy=(.50, y - .05), xytext=(.50, y + .05),
                    arrowprops={"arrowstyle": "-|>", "color": ARC_PALETTE["connector_grey"],
                                "lw": .8, "shrinkA": 0, "shrinkB": 0})


def plot_measurement(ax, panel, index, unit, ylabel, ymax, ticks, bindings):
    rows = []
    for x, (name, color, marker, measurements) in enumerate(GROUPS):
        values = [tile[index] for tile in measurements]
        items = [f"{name.lower()}-{tile}" for tile in range(1, len(values) + 1)]
        # Horizontal offsets separate tiles; they encode no variable.
        scatter = ax.scatter([x + offset for offset in (-.12, -.04, .04, .12)], values,
                             marker=marker, s=21, color=color, edgecolors="#231F20", linewidths=.4, zorder=3)
        bindings.bind(scatter, panel=panel, series=name, items=items, quantity="y")
        average = mean(values)
        mean_line = ax.hlines(average, x - .24, x + .24, color="#231F20", linewidth=1.2)
        bindings.bind(mean_line, panel=panel, series=name, items="arithmetic-mean", quantity="mean",
                      axis="segments_y", record="summary")
        bindings.bind_count(panel=panel, series=name, item="arithmetic-mean", quantity="y")
        for item, value in zip(items, values):
            rows.append(row(panel, name, "observation", item, "y", value,
                            unit, "same tile ID in B and C"))
        rows += [row(panel, name, "summary", "arithmetic-mean", "mean", average, unit,
                     "descriptive mean"),
                 row(panel, name, "summary", "arithmetic-mean", "n", len(values), "tiles",
                     "independent tiles")]
    ax.set(xlim=(-.45, 1.45), ylim=(0, ymax), ylabel=ylabel, yticks=ticks,
           xticks=range(len(GROUPS)), xticklabels=[group[0] for group in GROUPS])
    ax.set_xlabel("Cure condition")
    closed_box(ax)
    return rows


def main(stem=None):
    if stem is None:
        stem = Path(__file__).resolve().with_name("figure1")
    os.environ.setdefault("SOURCE_DATE_EPOCH", "0")  # Stable export timestamp.
    # Use Matplotlib's redistributable sans-serif, independent of system fonts.
    with apply_nature_style(), matplotlib.rc_context({"font.sans-serif": ["DejaVu Sans"]}):
        fig, (a, b, c) = plt.subplots(1, 3, figsize=(7, 2.53))
        fig.subplots_adjust(left=.06, right=.98, bottom=.25, top=.80, wspace=.61)
        fig.text(.06, .96, "Ceramic tile cure (synthetic data)", va="top", color=ACCENT)
        fig.text(.06, .91, "Four tiles per cure condition", va="top", fontsize=6, color=META_GREY)
        for label, ax in zip("abc", (a, b, c)):
            panel_letter(ax, label)
        workflow(a)
        rows = [row("A", "workflow", "schematic", "tile-assay", "none", "NA",
                    note="no numerical values")]
        bindings = FigureBindings()
        bindings.mark_schematic_axes(a)
        rows += plot_measurement(b, "B", 0, "%", "Water uptake (%)", 5, range(6), bindings)
        rows += plot_measurement(c, "C", 1, "MPa", "Bend strength (MPa)", 50, range(0, 51, 10), bindings)
        try:
            return export_figure(fig, stem, rows, ("A", "B", "C"), bindings=bindings,
                                 strict=True, strict_layout=True)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    main()
