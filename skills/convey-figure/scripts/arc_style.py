"""Local Matplotlib style and opaque helpers for publication figures."""

import math
import warnings
from contextlib import contextmanager
from random import Random
from statistics import mean, median

import matplotlib as mpl
from matplotlib import colors, font_manager

ARC_PALETTE = {
    "focal_blue": ("#00589D", "#0072B2"),
    "secondary_teal_green": ("#009E73", "#066839"),
    "warm_accent": ("#D55E00", "#FAA51A", "#B85C56"),
    "muted_baselines": ("#969696", "#BDBFC1", "#D8D9DA"),
    "primary_ink": "#231F20",
    "connector_grey": "#929497",
    "slate_baseline": "#475569",
    "cloud_grey": "#CBD5E1",
}
ARC_PASTELS = {
    "sky": "#E8F2F8",
    "sage": "#EDF5EF",
    "lilac": "#F3ECF5",
    "peach": "#FCEFE9",
    "neutral_grey": "#EFF0F0",
}

ARC_SEQUENTIAL_TEAL_NAVY = ("#99D8C9", "#41AE76", "#2B8CBE", "#084081")

ACCENT = "#3B6FA0"
GREY = "#B8B8B8"
GREY_LIGHT = "#D0D0D0"
GREY_DARK = "#767676"
META_GREY = "#888888"
RED_PERTURB = "#D62728"  # Mutation, perturbation, error or variant position; not a data series.
PASS_GREEN = "#009E73"
FAIL_MAGENTA = "#C51B8A"
OFF_PALETTE_TEAL = "#2E8B8B"

NATURE_PALETTE = {
    "accent": ACCENT,
    "grey": GREY,
    "grey_light": GREY_LIGHT,
    "grey_dark": GREY_DARK,
    "meta_grey": META_GREY,
    "red_perturb": RED_PERTURB,
    "pass_green": PASS_GREEN,
    "fail_magenta": FAIL_MAGENTA,
    "off_palette_teal": OFF_PALETTE_TEAL,
}


def tint(hex_color, factor):
    """Return an opaque hex color, blended a fraction ``factor`` toward white."""
    if not 0 <= factor <= 1:
        raise ValueError("tint factor must be between 0 and 1")
    rgb = colors.to_rgb(hex_color)
    return colors.to_hex([channel + (1 - channel) * factor for channel in rgb]).upper()


def _sans_serif():
    for family in ("Arial", "Helvetica", "Liberation Sans", "Arimo"):
        try:
            font_manager.findfont(family, fallback_to_default=False)
        except ValueError:
            continue
        return family
    warnings.warn("Arial, Helvetica, Liberation Sans and Arimo are unavailable; using DejaVu Sans.",
                  RuntimeWarning, stacklevel=3)
    return "DejaVu Sans"


@contextmanager
def apply_nature_style():
    """Apply Nature-grade defaults locally; construct and export inside this context."""
    sans = _sans_serif()
    ink = ARC_PALETTE["primary_ink"]
    with mpl.rc_context({
        "font.family": "sans-serif",
        "font.sans-serif": [sans, "DejaVu Sans"] if sans != "DejaVu Sans" else [sans],
        "font.size": 7,
        "axes.labelsize": 7,
        "axes.titlesize": 7,
        "axes.titleweight": "normal",
        "legend.fontsize": 6,
        "xtick.labelsize": 5,
        "ytick.labelsize": 5,
        **{f"axes.spines.{side}": True for side in ("top", "right", "bottom", "left")},
        "axes.linewidth": 0.6,
        "axes.grid": False,
        "axes.xmargin": 0.04,
        "axes.ymargin": 0.04,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.top": False,
        "ytick.right": False,
        "xtick.bottom": True,
        "ytick.left": True,
        "text.color": ink,
        "axes.labelcolor": ink,
        "axes.edgecolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.transparent": False,
        "legend.frameon": False,
        "legend.framealpha": 1,
        "text.usetex": False,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "pdf.use14corefonts": False,
        "ps.useafm": False,
    }):
        yield


def arc_style_context():
    """Compatibility entry point for the local publication-style context."""
    return apply_nature_style()


def closed_box(ax, lw=0.6):
    """Show all four Cartesian spines, with outward ticks and no gridlines."""
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set(visible=True, linewidth=lw, color=ARC_PALETTE["primary_ink"])
    ax.tick_params(axis="both", which="both", direction="out", length=3, width=lw,
                   top=False, right=False, bottom=True, left=True)
    ax.grid(False, which="both")


def despine(ax):
    """Remove top/right spines and ticks on an existing Cartesian axes."""
    for side in ("top", "right"):
        if side in ax.spines:
            ax.spines[side].set_visible(False)
    ax.tick_params(axis="both", which="both", top=False, right=False, direction="out")


def _panel_label(ax, label, fontsize):
    return ax.annotate(label, (0, 1), xycoords="axes fraction", xytext=(0, 3),
                       textcoords="offset points", ha="left", va="bottom", fontsize=fontsize,
                       fontfamily="sans-serif", fontweight="bold", annotation_clip=False)


def panel_letter(ax, letter, *, fontsize=9):
    """Add a lowercase, unpunctuated panel letter above the top-left corner."""
    return _panel_label(ax, letter.strip().strip("().").strip().lower(), fontsize)


def add_panel_label(ax, label):
    """Compatibility helper for an explicitly cased panel label."""
    return _panel_label(ax, label, 9)


def two_tier_label(name, metadata):
    """Return (name, metadata) as separate strings for stacked ticks or callouts.

    Draw the first tier in ink at 7 pt and the second in ``META_GREY`` at 6 pt.
    Keeping the strings separate lets each tier have its own color and size.
    """
    return str(name), str(metadata)


def ours_vs_grey_palette(n_baselines, *, accent=ACCENT, dark=GREY_DARK, light=GREY_LIGHT):
    """Return the focal color and distinct opaque baseline swatches, dark to light."""
    if n_baselines < 0:
        raise ValueError("n_baselines must be non-negative")
    if n_baselines <= 1:
        return accent, [GREY] if n_baselines == 1 else []
    endpoints = list(zip(colors.to_rgb(dark), colors.to_rgb(light)))
    ramp = [colors.to_hex([lo + (hi - lo) * i / (n_baselines - 1) for lo, hi in endpoints]).upper()
            for i in range(n_baselines)]
    if len(set(ramp)) != n_baselines:
        raise ValueError("Too many baselines for distinct steps between dark and light")
    return accent, ramp


def goodness_arrow(ax, label, *, direction="up", location="left", fontsize=6, color=META_GREY):
    """Draw an upright goodness cue in the given margin; leave room for it in the figure."""
    arrows = {"up": "↑", "down": "↓", "left": "←", "right": "→"}
    if direction not in arrows:
        raise ValueError(f"Unknown goodness arrow direction: {direction!r}")

    def axis_bbox(axis):
        return lambda renderer: axis.get_tightbbox(renderer) or ax.bbox

    locations = {
        "left": ((0, 0.5), (axis_bbox(ax.yaxis), "axes fraction"), (-4, 0), "right", "center"),
        "bottom": ((0.5, 0), ("axes fraction", axis_bbox(ax.xaxis)), (0, -4), "center", "top"),
        "top-left": ((0, 1), "axes fraction", (0, 4), "left", "bottom"),
        "top-right": ((1, 1), "axes fraction", (0, 4), "right", "bottom"),
    }
    if location not in locations:
        raise ValueError(f"Unknown goodness arrow location: {location!r}")
    xy, coords, offset, ha, va = locations[location]
    return ax.annotate(f"{arrows[direction]} {label}".rstrip(), xy, xycoords=coords, xytext=offset,
                       textcoords="offset points", ha=ha, va=va, rotation=0, fontsize=fontsize,
                       color=colors.to_rgb(color), annotation_clip=False)


def _strip_groups(categories, groups, ours_index, accent):
    categories = list(categories)
    groups = [tuple(map(float, group)) for group in groups]
    if len(categories) != len(groups) or not 0 <= ours_index < len(groups):
        raise ValueError("Supply one group per category and a valid ours_index")
    if any(not group or not all(map(math.isfinite, group)) for group in groups):
        raise ValueError("Each group must contain at least one observation and only finite values")
    accent, greys = ours_vs_grey_palette(len(groups) - 1, accent=colors.to_hex(accent).upper())
    greys.insert(ours_index, accent)
    return categories, groups, greys


def _plot_strips(ax, categories, groups, swatches, ours_index, jitter, seed, horizontal):
    rng = Random(seed)
    strips = []
    for i, (group, swatch) in enumerate(zip(groups, swatches)):
        offsets = [i + rng.uniform(-jitter, jitter) for _ in group]
        x, y = (group, offsets) if horizontal else (offsets, group)
        edge = swatch if i == ours_index else ARC_PALETTE["primary_ink"]
        strips.append(ax.scatter(x, y, s=13, facecolors=tint(swatch, 0.7), edgecolors=edge,
                                 linewidths=0.5, zorder=3))
    set_ticks = ax.set_yticks if horizontal else ax.set_xticks
    set_ticks(range(len(categories)), categories)
    return strips


def _relative_luminance(color):
    """Return the relative luminance of an sRGB color."""
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
              for c in colors.to_rgb(color)]
    return sum(weight * channel for weight, channel in zip((0.2126, 0.7152, 0.0722), linear))


def _median_ticks(ax, values, swatches, half_width, horizontal, *, zorder):
    draw = ax.vlines if horizontal else ax.hlines
    return [draw(value, i - half_width, i + half_width, colors=color,
                 linewidths=1.4, zorder=zorder)
            for i, (value, color) in enumerate(zip(values, swatches))]


def bar_with_strip(ax, categories, groups, *, ours_index=0, accent=ACCENT, jitter=0.14,
                   seed=0, show_median=False, bar_width=0.62, horizontal=False):
    """Plot group means as opaque bars and all observations as seeded jittered dots.

    Return a dict: ``bars`` is the bar container, ``strips`` and ``medians``
    hold artists in category order, and ``colors`` lists the bar swatches.
    ``medians`` is empty unless requested, and ``zero_marks`` holds dots only
    for groups with a near-zero mean.
    """
    categories, groups, swatches = _strip_groups(categories, groups, ours_index, accent)
    averages = [mean(group) for group in groups]
    if horizontal:
        bars = ax.barh(range(len(groups)), averages, height=bar_width, color=swatches, edgecolor="none")
    else:
        bars = ax.bar(range(len(groups)), averages, width=bar_width, color=swatches, edgecolor="none")
    strips = _plot_strips(ax, categories, groups, swatches, ours_index, jitter, seed, horizontal)
    medians = []
    if show_median:
        values = [median(group) for group in groups]
        # A white tick vanishes on the white axes if it lies beyond the bar.
        inks = ["white" if min(0, avg) < value < max(0, avg) and _relative_luminance(color) < 0.35
                else ARC_PALETTE["primary_ink"] for value, avg, color in zip(values, averages, swatches)]
        medians = _median_ticks(ax, values, inks, bar_width * 0.3, horizontal, zorder=2.5)
    zero_marks = []
    for i, (value, color) in enumerate(zip(averages, swatches)):
        if math.isclose(value, 0, abs_tol=1e-12):
            x, y = (0, i) if horizontal else (i, 0)
            zero_marks.append(ax.scatter(x, y, s=13, color=color, edgecolors=ARC_PALETTE["primary_ink"],
                                         linewidths=0.5, zorder=4, clip_on=False))
    return {"bars": bars, "strips": strips, "medians": medians, "zero_marks": zero_marks,
            "colors": swatches}


def strip_with_median(ax, categories, groups, *, ours_index=0, accent=ACCENT, jitter=0.14,
                      seed=0, horizontal=False):
    """Plot raw observations plus one bold median tick per category; return the artists."""
    categories, groups, swatches = _strip_groups(categories, groups, ours_index, accent)
    strips = _plot_strips(ax, categories, groups, swatches, ours_index, jitter, seed, horizontal)
    medians = _median_ticks(ax, [median(group) for group in groups], swatches, 0.23, horizontal, zorder=4)
    return {"strips": strips, "medians": medians, "colors": swatches}


def end_of_line_labels(ax, series_endpoints, *, min_gap_frac=0.05, x_pad_frac=0.02, fontsize=6):
    """Place ``(y, text, color)`` endpoints in the right gutter, preserving vertical order.

    Call after choosing limits and layout, and reserve room on the right. The
    minimum center spacing is a fraction of axes height, increased as needed
    for the rendered text. Labels can extend beyond the axes if densely packed.
    Returns the Text artists in input order.
    """
    endpoints = list(series_endpoints)
    if not endpoints:
        return []
    fig = ax.get_figure()
    fig.draw_without_rendering()
    renderer = fig._get_renderer()
    # Work in display coordinates so log scales, inverted axes and unequal
    # text heights are handled without converting the gap to data units.
    targets = [ax.get_yaxis_transform().transform((0, y))[1] for y, _, _ in endpoints]
    if not all(map(math.isfinite, targets)):
        raise ValueError("End-of-line label endpoints must be finite on the y axis")
    artists = [ax.text(1 + x_pad_frac, 0, text, transform=ax.transAxes, ha="left", va="center",
                       fontsize=fontsize, color=colors.to_rgb(color), clip_on=False)
               for _, text, color in endpoints]
    order = sorted(range(len(artists)), key=targets.__getitem__)
    halves = [artists[i].get_window_extent(renderer).height / 2 for i in order]
    gaps = [max(min_gap_frac * ax.bbox.height, a + b + renderer.points_to_pixels(1.5))
            for a, b in zip(halves, halves[1:])]
    extra = max(0, sum(gaps) + halves[0] + halves[-1] - ax.bbox.height) / 2
    lower = ax.bbox.y0 + halves[0] - extra
    upper = ax.bbox.y1 - halves[-1] + extra
    centers = [max(targets[order[0]], lower)]
    for i, gap in enumerate(gaps, start=1):
        centers.append(max(targets[order[i]], centers[-1] + gap))
    centers[-1] = min(centers[-1], upper)
    for i in reversed(range(len(gaps))):
        centers[i] = min(centers[i], centers[i + 1] - gaps[i])
    for i, center in zip(order, centers):
        artists[i].set_y((center - ax.bbox.y0) / ax.bbox.height)
    return artists
