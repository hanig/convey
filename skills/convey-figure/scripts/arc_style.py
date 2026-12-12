"""Local Matplotlib style for opaque Arc-style publication figures."""

import warnings
from contextlib import contextmanager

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
def arc_style_context():
    """Apply Arc defaults locally; construct and export the figure inside this context."""
    sans = _sans_serif()
    ink = ARC_PALETTE["primary_ink"]
    with mpl.rc_context({
        "font.family": "sans-serif",
        "font.sans-serif": [sans, "DejaVu Sans"] if sans != "DejaVu Sans" else [sans],
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 9,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.bottom": True,
        "axes.spines.left": True,
        "axes.linewidth": 0.65,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.width": 0.65,
        "ytick.major.width": 0.65,
        "xtick.top": False,
        "ytick.right": False,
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


def despine(ax):
    """Remove top/right spines and ticks on an existing Cartesian axes."""
    for side in ("top", "right"):
        if side in ax.spines:
            ax.spines[side].set_visible(False)
    ax.tick_params(axis="both", which="both", top=False, right=False, direction="out")


def add_panel_label(ax, label):
    """Add a bold label flush left above the axes, offset by three points."""
    return ax.annotate(label, (0, 1), xycoords="axes fraction", xytext=(0, 3),
                       textcoords="offset points", ha="left", va="bottom",
                       fontsize=11, fontweight="bold", annotation_clip=False)
