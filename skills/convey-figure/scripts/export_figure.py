"""Export matching PDF, EPS, and source-data TSV from a Matplotlib figure.

Pass an iterable of row mappings with the keys, in TSV order: panel, series,
record, item, quantity, value, unit, note. Use the values passed to the plot,
not values inferred from rendered marks. Unit and note can be empty. Summary
series need a companion quantity=n row. Use value=NA, note=missing for missing
values, record=input for undrawn provenance, and record=schematic, quantity=none,
value=NA, note=no numerical values for conceptual panels. Pass panel IDs
explicitly, e.g. ("A", "B"), and use FigureBindings to verify mark fidelity.

Matplotlib is required for export; PyMuPDF verifies PDF fonts and renders the
PDF preview. Without PyMuPDF, opt out of the preview with render_png=False and
use a separate PDF renderer and font inspection tool. EPS visual verification
requires Ghostscript as well as PyMuPDF.
"""

import argparse
import csv
import math
import os
import re
import shutil
import subprocess
import sys
import warnings
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

COLUMNS = ("panel", "series", "record", "item", "quantity", "value", "unit", "note")
RECORDS = frozenset(("observation", "summary", "interval", "reference", "annotation",
                     "stat", "cell", "schematic", "input"))
QUANTITIES = frozenset(("x", "y", "mean", "median", "sd", "se", "ci_low", "ci_high",
                        "iqr_low", "iqr_high", "n", "p_value", "effect_size", "reference",
                        "cell", "annotation", "none"))
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _panel_ids(declared_panels):
    if isinstance(declared_panels, str):
        declared_panels = declared_panels.split(",")
    panels = {panel.strip() for panel in declared_panels}
    if not panels or "" in panels:
        raise ValueError("Supply at least one panel ID and no empty IDs")
    return panels


def _write_tsv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        stream.write("\t".join(COLUMNS) + "\n")
        for line, row in enumerate(rows, start=2):
            if set(row) != set(COLUMNS):
                raise ValueError(f"TSV row {line}: expected exactly {', '.join(COLUMNS)}")
            values = [str(row[key]) if row[key] is not None else "" for key in COLUMNS]
            if any(any(char in value for char in "\t\r\n\x00") for value in values):
                raise ValueError(f"TSV row {line}: fields cannot contain tabs, newlines, or NUL")
            stream.write("\t".join(values) + "\n")


def _validate_tsv(path, panels):
    seen, summaries, counts = set(), set(), set()
    values, intervals = {}, defaultdict(lambda: defaultdict(list))
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t", quotechar=None, quoting=csv.QUOTE_NONE)
        if tuple(next(reader, ())) != COLUMNS:
            raise ValueError(f"TSV header must be exactly: {', '.join(COLUMNS)}")
        for line, fields in enumerate(reader, start=2):
            prefix = f"TSV row {line}"
            if len(fields) != len(COLUMNS) or any("\x00" in field for field in fields):
                raise ValueError(f"{prefix}: expected {len(COLUMNS)} fields without NUL")
            panel, series, record, item, quantity, value, _unit, note = fields
            if not all(field.strip() for field in (panel, series, item)):
                raise ValueError(f"{prefix}: panel, series, and item must be specified")
            if record not in RECORDS:
                raise ValueError(f"{prefix}: unknown record {record!r}")
            if quantity not in QUANTITIES:
                raise ValueError(f"{prefix}: unknown quantity {quantity!r}")
            if record == "schematic":
                if (quantity, value, note) != ("none", "NA", "no numerical values"):
                    raise ValueError(f"{prefix}: schematic requires none, NA, and no numerical values")
            elif quantity == "none":
                raise ValueError(f"{prefix}: quantity=none is reserved for schematic rows")
            elif value == "NA":
                if note != "missing":
                    raise ValueError(f"{prefix}: NA requires note=missing")
            elif not _NUMBER.fullmatch(value):
                raise ValueError(f"{prefix}: expected a numeric value or literal NA; got {value!r}")
            try:
                number = None if value == "NA" else Decimal(value)
            except InvalidOperation:
                raise ValueError(f"{prefix}: malformed number {value!r}") from None
            if quantity == "n" and (number is None or number <= 0 or number != number.to_integral_value()):
                raise ValueError(f"{prefix}: quantity=n requires a positive integer, not {value!r}")
            if quantity == "p_value" and number is not None and not 0 <= number <= 1:
                raise ValueError(f"{prefix}: p_value must be between 0 and 1")
            record_key = panel, series, record, item, quantity
            if values.setdefault(record_key, number) != number:
                raise ValueError(f"{prefix}: conflicting duplicate row for {record_key}")
            if number is not None and quantity in ("ci_low", "ci_high", "iqr_low", "iqr_high"):
                intervals[panel, series, item][quantity].append(number)
            seen.add(panel)
            key = panel, series
            if record == "summary":
                summaries.add(key)
            if quantity == "n":
                counts.add(key)
    if panels is not None and (missing := panels - seen):
        raise ValueError(f"TSV missing declared panel(s): {', '.join(sorted(missing))}")
    if not seen:
        raise ValueError("TSV requires at least one data or schematic row")
    if missing := summaries - counts:
        groups = ", ".join(f"{panel}/{series}" for panel, series in sorted(missing))
        raise ValueError(f"TSV missing companion quantity=n row for {groups}")
    for key, quantities in intervals.items():
        for low, high in (("ci_low", "ci_high"), ("iqr_low", "iqr_high")):
            if low in quantities and high in quantities and max(quantities[low]) > min(quantities[high]):
                raise ValueError(f"TSV {key}: {low} must be <= {high}")
    return values


def _has_partial_alpha(alpha):
    if alpha is None:
        return False
    # Alpha is a scalar or a Matplotlib-provided array (e.g. a collection or image).
    if hasattr(alpha, "shape"):
        return bool(((0 < alpha) & (alpha < 1)).any())
    return 0 < alpha < 1


def _reject_partial_alpha(fig):
    import numpy as np
    from matplotlib.axes import Axes
    from matplotlib.collections import Collection
    from matplotlib.colors import to_rgba
    from matplotlib.image import AxesImage, BboxImage, FigureImage
    from matplotlib.legend import Legend
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.text import Annotation, Text

    rasterized_axes = set()

    def visit(artist, *, flattened=False, legend_frame=False):
        if not artist.get_visible():
            return
        if isinstance(artist, Axes) and artist.get_rasterized() is True:
            rasterized_axes.add(artist)
            # Only a rasterized group with a drawn opaque backdrop flattens
            # alpha. Mark-only rasterization still hands PS transparent pixels.
            flattened = flattened or (artist.axison and artist.get_frame_on() and
                                       artist.patch.get_visible() and
                                       artist.patch.get_facecolor()[3] == 1)

        children = artist.get_children()
        if isinstance(artist, Text):
            # The background and arrow paint independently of the text's alpha.
            children = [*children, artist.get_bbox_patch()]
            if isinstance(artist, Annotation):
                children.append(artist.arrow_patch)
        for child in children:
            if child is not None:
                visit(child, flattened=flattened,
                      legend_frame=isinstance(artist, Legend) and child is artist.get_frame())

        alpha = artist.get_alpha()
        if isinstance(artist, (AxesImage, BboxImage, FigureImage)):
            data = artist.get_array()
            if not flattened and data is not None and (
                (alpha is not None and (np.asarray(alpha) < 1).any()) or
                (artist.to_rgba(data)[..., 3] < 1).any()
            ):
                raise ValueError(
                    f"Partial transparency (including zero alpha) on {type(artist).__name__} "
                    "cannot be exported to EPS; flatten raster alpha against the backdrop "
                    "or set an opaque colormap bad color for missing values."
                )
            return
        if flattened or not isinstance(artist, (Line2D, Patch, Collection, Text)):
            return

        def check(alpha, detail=""):
            if _has_partial_alpha(alpha):
                hint = (" Set legend.framealpha=1 (or pass framealpha=1) or use frameon=False."
                        if legend_frame else "")
                raise ValueError(
                    f"Partial transparency on {type(artist).__name__}{detail} cannot be exported "
                    f"to EPS; use an opaque color or tint().{hint}"
                )

        for effect in artist.get_path_effects() or ():
            # Matplotlib's standard path effects can override the artist's
            # graphics context, or paint a separate shadow/patch altogether.
            gc = getattr(effect, "_gc", {})
            detail = f" path effect {type(effect).__name__}"
            check(gc.get("alpha", getattr(effect, "_alpha", None)), detail)
            for name in ("foreground", "facecolor", "edgecolor", "hatch_color"):
                if (color := gc.get(name)) is not None:
                    check(to_rgba(color)[3], detail)
            if (color := getattr(effect, "_shadow_rgbFace", None)) is not None:
                check(to_rgba(color)[3], detail)
            if isinstance(patch := getattr(effect, "patch", None), Patch):
                visit(patch)
        check(alpha)
        if getattr(alpha, "ndim", 0) == 0 and alpha == 0:
            return  # Scalar zero overrides vector colors, but not decorations/path effects.
        if isinstance(artist, Line2D):
            for color in (artist.get_color(), artist.get_gapcolor(), artist.get_markerfacecolor(),
                          artist.get_markerfacecoloralt(), artist.get_markeredgecolor()):
                if color is not None:
                    check(to_rgba(color)[3])
        elif isinstance(artist, Collection):
            artist.update_scalarmappable()
            for rgba in (artist.get_facecolors(), artist.get_edgecolors()):
                check(rgba[..., 3])
        elif isinstance(artist, Patch):
            for color in (artist.get_facecolor(), artist.get_edgecolor()):
                check(color[3])
            if artist.get_hatch() and hasattr(artist, "get_hatchcolor"):
                check(artist.get_hatchcolor()[3])
        elif isinstance(artist, Text):
            check(to_rgba(artist.get_color())[3])

    visit(fig)
    return len(rasterized_axes)


_BINDING_AXES = frozenset(("x", "y", "height", "width", "value", "segments_y", "segments_x"))
_NON_DISPLAY_RECORDS = frozenset(("schematic", "input"))


class _Binding(NamedTuple):
    artist: object
    keys: tuple
    scalar: bool
    axis: str
    transform: object
    rtol: float
    atol: float


class FigureBindings:
    """Identify which source records each live Matplotlib artist depicts.

    Sequences follow element order (image cells in row-major order); include
    IDs for NaN/masked elements paired with TSV rows marked NA/missing. A
    scalar item can represent a constant-coordinate line/segment, e.g. a mean
    hline. Bind multiple quantities to an artist with separate calls. Values
    are checked in native units; axes clipping is checked in display space.
    """

    def __init__(self):
        self._marks = []
        self._counts = {}
        self._decorative = set()
        self._schematic_axes = set()

    def bind(self, artist, *, panel, series, items, quantity, axis="y",
             record="observation", transform=None, rtol=1e-6, atol=1e-6):
        if axis not in _BINDING_AXES:
            raise ValueError(f"Unknown binding axis {axis!r}")
        scalar = isinstance(items, str)
        items = (items,) if scalar else tuple(items)
        if not items or not all(isinstance(item, str) and item.strip() for item in items):
            raise ValueError("Binding items must be nonempty strings")
        if len(set(items)) != len(items):
            raise ValueError("A binding sequence must name a distinct item for each element")
        if not all(math.isfinite(tol) and tol >= 0 for tol in (rtol, atol)):
            raise ValueError("Binding tolerances must be finite and nonnegative")
        keys = tuple((panel, series, record, item, quantity) for item in items)
        self._marks.append(_Binding(artist, keys, scalar, axis, transform, rtol, atol))

    def bind_count(self, *, panel, series, item, quantity=None, expected_n=None, count_from_observations=True):
        """Explicitly check a TSV n; unbound counts only receive schema validation.

        Supply an independent expected_n (e.g. animals rather than technical
        replicates), or count distinct IDs among non-missing input and bound
        observation rows in this panel/series. In the latter case, quantity
        restricts the rows used to count. False disables counting IDs.
        """
        if expected_n is None and not count_from_observations:
            return
        if quantity is not None and (quantity not in QUANTITIES or quantity in ("n", "none")):
            raise ValueError(f"Invalid sample count quantity {quantity!r}")
        if expected_n is not None:
            try:
                expected_n = Decimal(str(expected_n))
            except InvalidOperation:
                raise ValueError("expected_n must be a positive integer") from None
            if not expected_n.is_finite() or expected_n <= 0 or expected_n != expected_n.to_integral_value():
                raise ValueError("expected_n must be a positive integer")
        key = panel, series, item
        spec = quantity, expected_n
        if self._counts.setdefault(key, spec) != spec:
            raise ValueError(f"Conflicting sample count bindings for {key}")

    def mark_decorative(self, artist):
        """Exclude an explanatory artist (or bar container) from coverage."""
        self._decorative.update(_binding_artists(artist))

    def mark_schematic_axes(self, ax):
        """Exclude a schematic Axes, or tag it with gid='convey:panel:<panel>' instead."""
        self._schematic_axes.add(ax)


def _binding_artists(artist):
    from matplotlib.container import BarContainer

    if isinstance(artist, BarContainer):
        return tuple(artist.patches)
    return tuple(artist) if isinstance(artist, (list, tuple)) else (artist,)


def _has_marker(marker):
    return marker is not None and not (isinstance(marker, str) and marker in ("None", "", " "))


def _display_inventory(fig, schematic_panels, bindings):
    import numpy as np
    from matplotlib.axes import Axes
    from matplotlib.axis import Axis
    from matplotlib.collections import Collection, PathCollection, QuadMesh
    from matplotlib.colors import to_rgba
    from matplotlib.figure import FigureBase
    from matplotlib.image import AxesImage, BboxImage, FigureImage
    from matplotlib.legend import Legend
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.spines import Spine
    from matplotlib.text import Text

    display, non_drawing = set(), set()
    has_visible_text = False
    decorative = bindings._decorative if bindings is not None else set()
    schematic_axes = bindings._schematic_axes if bindings is not None else set()

    def has_points(artist, points):
        if np.isfinite(points).all(axis=1).any():
            return True
        if points.size:
            # Missing coordinate slots require a binding but cannot satisfy the blank check.
            non_drawing.add(artist)
        return False

    def has_geometry(artist):
        alpha = artist.get_alpha()
        if alpha is not None and not np.any(np.asarray(alpha) > 0):
            return False
        if isinstance(artist, Line2D):
            paints = artist.get_linestyle() != "None" or _has_marker(artist.get_marker())
            return paints and has_points(artist, artist.get_xydata())
        if isinstance(artist, PathCollection):
            offsets = np.ma.asarray(artist.get_offsets(), dtype=float).filled(np.nan)
            return bool(artist.get_paths()) and has_points(artist, offsets)
        if isinstance(artist, QuadMesh):
            return bool(artist.get_coordinates().size)
        if isinstance(artist, Collection):
            return any(len(path.vertices) for path in artist.get_paths() or ())
        if isinstance(artist, Patch):
            return bool(artist.get_facecolor()[3] or artist.get_edgecolor()[3] or
                        artist.get_hatch() or artist.get_path_effects())
        if isinstance(artist, (AxesImage, BboxImage, FigureImage)):
            data = artist.get_array()
            return data is not None and bool(data.size)
        return False

    def visit(artist):
        nonlocal has_visible_text
        if not artist.get_visible() or isinstance(artist, (Axis, Spine, Legend)):
            return
        gid = artist.get_gid()
        if artist in decorative or gid == "convey:decor":
            return
        if isinstance(artist, Axes):
            panel = gid.removeprefix("convey:panel:") if isinstance(gid, str) else None
            if artist in schematic_axes or panel in schematic_panels:
                return
        if isinstance(artist, Text):
            if artist.get_text().strip() and to_rgba(artist.get_color(), artist.get_alpha())[3] > 0:
                has_visible_text = True
        elif has_geometry(artist):
            display.add(artist)
        background = artist.patch if isinstance(artist, (Axes, FigureBase)) else None
        for child in artist.get_children():
            if child is not background:
                visit(child)

    visit(fig)
    return display | non_drawing, bool(display), has_visible_text


def _view_box(artist):
    """Return a tolerant axes view box in display coordinates, if clipped."""
    import numpy as np

    ax = artist.axes
    if ax is None or not artist.get_clip_on():
        return None
    limits = np.asarray((ax.get_xlim(), ax.get_ylim()), dtype=float)  # Resolve stale autoscale first.
    if (not np.isfinite(limits).all() or np.any(limits[:, 0] == limits[:, 1]) or
            ax.bbox.width <= 0 or ax.bbox.height <= 0):
        return None
    return ax.bbox.padded(1e-7)


def _clipped_points(artist, points, transform, *, markers=(), half_stroke=0):
    import numpy as np

    box = _view_box(artist)
    if box is None:
        return np.zeros(len(points), dtype=bool)
    xy = transform.transform(np.ma.asarray(points, dtype=float).filled(np.nan))
    if not markers:
        x, y = xy.T
        return ~((box.xmin <= x) & (x <= box.xmax) & (box.ymin <= y) & (y <= box.ymax))
    strokes = np.broadcast_to(half_stroke, (len(points),))
    # Move the padded view box into each glyph's local display coordinates.
    # This is equivalent to translating the glyph but reuses its prepared path.
    return np.fromiter((
        not (np.isfinite([x, y]).all() and markers[i % len(markers)].intersects_bbox(
            box.padded(strokes[i]).translated(-x, -y), filled=True))
        for i, (x, y) in enumerate(xy)
    ), dtype=bool, count=len(points))


def _scatter_markers(artist, count):
    import numpy as np
    from matplotlib.transforms import Affine2D

    paths, matrices = artist.get_paths(), artist.get_transforms()
    if not count or not len(paths):
        return (), 0
    if not len(matrices):
        matrices = np.eye(3)[None, ...]
    # Collection.draw has already set the size matrices in display pixels.
    # Matplotlib cycles paths and size transforms into glyphs, then cycles glyphs over offsets.
    transform = artist.get_transform()
    markers = tuple(
        (Affine2D(matrices[i % len(matrices)]) + transform).transform_path(paths[i % len(paths)])
        for i in range(min(count, max(len(paths), len(matrices))))
    )
    edge_alpha = np.resize(artist.get_edgecolors()[:, 3], count)
    linewidths = np.resize(artist.get_linewidths(), count)
    half_stroke = np.where(edge_alpha > 0, 0.5 * linewidths, 0) * (artist.get_figure(root=True).dpi / 72)
    return markers, half_stroke


def _clipped_paths(artist, paths, *, filled=False):
    import numpy as np
    from matplotlib.path import Path as MplPath

    box = _view_box(artist)
    if box is None:
        return [False] * len(paths)

    def intersects(path):
        screen = artist.get_transform().transform_path(path)
        finite = np.isfinite(screen.vertices).all(axis=1)
        if not finite.any():
            return False
        if filled:
            return finite.all() and screen.intersects_bbox(box, filled=True)
        # Do not connect separate stroke runs across NaNs or MOVETO boundaries.
        breaks = ~finite
        if screen.codes is not None:
            breaks |= screen.codes == MplPath.MOVETO
        if not breaks.any():
            return screen.intersects_bbox(box, filled=False)
        for vertices in np.split(screen.vertices, np.flatnonzero(breaks)):
            vertices = vertices[np.isfinite(vertices).all(axis=1)]
            if len(vertices) and MplPath(vertices).intersects_bbox(box, filled=False):
                return True
        return False

    return [not intersects(path) for path in paths]


def _clipped_image_cells(artist, shape):
    import numpy as np

    rows, cols = shape
    box = _view_box(artist)
    if box is None:
        return np.zeros(rows * cols, dtype=bool)
    left, right, bottom, top = artist.get_extent()
    if artist.origin == "upper":
        bottom, top = top, bottom
    x, y = np.meshgrid(np.linspace(left, right, cols + 1), np.linspace(bottom, top, rows + 1))
    screen = artist.get_transform().transform(np.column_stack((x.ravel(), y.ravel())))
    screen_x, screen_y = screen.reshape(rows + 1, cols + 1, 2).transpose(2, 0, 1)

    def corners(coord):
        return np.stack((coord[:-1, :-1], coord[1:, :-1], coord[:-1, 1:], coord[1:, 1:]))

    x, y = corners(screen_x), corners(screen_y)
    return ~((x.max(axis=0) >= box.xmin) & (x.min(axis=0) <= box.xmax) &
             (y.max(axis=0) >= box.ymin) & (y.min(axis=0) <= box.ymax)).ravel()


def _binding_geometry(binding, artists):
    """Return item coordinates and view clipping flags, or None if unsupported."""
    import numpy as np
    from matplotlib.collections import LineCollection, PathCollection
    from matplotlib.colors import to_rgba
    from matplotlib.image import AxesImage, BboxImage, FigureImage
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    from matplotlib.transforms import Affine2D

    axis = binding.axis
    if artists and all(isinstance(artist, Rectangle) for artist in artists):
        if axis in ("x", "y", "height", "width"):
            coords = [getattr(artist, f"get_{axis}")() for artist in artists]
            clipped = [_clipped_paths(artist, [artist.get_path()],
                                      filled=bool(artist.get_facecolor()[3] or artist.get_hatch()))[0]
                       for artist in artists]
            return coords, clipped
        return None
    if len(artists) != 1:
        return None
    artist = artists[0]
    if isinstance(artist, Line2D) and axis in ("x", "y"):
        points = artist.get_xydata()
        coords = points[:, int(axis == "y")]
        markers, half_stroke = (), 0
        if _has_marker(artist.get_marker()):
            px_per_pt = artist.get_figure(root=True).dpi / 72
            marker = artist._marker  # Use the same normalized marker path and transform as Line2D.draw.
            markers = (marker.get_path().transformed(
                marker.get_transform() + Affine2D().scale(artist.get_markersize() * px_per_pt)),)
            if to_rgba(artist.get_markeredgecolor(), artist.get_alpha())[3] > 0:
                half_stroke = 0.5 * artist.get_markeredgewidth() * px_per_pt
        clipped = _clipped_points(artist, points, artist.get_transform(), markers=markers, half_stroke=half_stroke)
        if binding.scalar:
            outside = clipped.all()
            if outside and artist.get_linestyle() != "None":
                outside = _clipped_paths(artist, [artist.get_path()])[0]
            return [coords], [outside]
        return coords, clipped
    if isinstance(artist, PathCollection) and axis in ("x", "y"):
        points = artist.get_offsets()
        markers, half_stroke = _scatter_markers(artist, len(points))
        clipped = _clipped_points(artist, points, artist.get_offset_transform(),
                                  markers=markers, half_stroke=half_stroke)
        return points[:, int(axis == "y")], clipped
    if isinstance(artist, LineCollection) and axis in ("x", "y", "segments_x", "segments_y"):
        segments = [np.asarray(segment).reshape(-1, 2) for segment in artist.get_segments()]
        coords = [segment[:, int(axis.endswith("y"))] if len(segment) else [np.nan] for segment in segments]
        return coords, _clipped_paths(artist, artist.get_paths())
    if isinstance(artist, (AxesImage, BboxImage, FigureImage)) and axis == "value":
        data = artist.get_array()
        if data is not None and data.ndim == 2:
            clipped = _clipped_image_cells(artist, data.shape) if isinstance(artist, AxesImage) else [False] * data.size
            return data.ravel(), clipped
    return None


def _artist_label(artist):
    fields = (f"label={label!r}" if (label := artist.get_label()) else "",
              f"gid={gid!r}" if (gid := artist.get_gid()) else "",
              f"axes={tag!r}" if (tag := getattr(artist.axes, "get_gid", lambda: None)()) else "")
    return " ".join((type(artist).__name__, *(field for field in fields if field)))


def _check_counts(values, expected, matched, bindings):
    if bindings is None or not bindings._counts:
        return 0, [], []

    def item_ids(keys, record_type):
        groups = defaultdict(set)
        for panel, series, record, item, quantity in keys:
            if record == record_type:
                groups[panel, series, quantity].add(item)
                groups[panel, series, None].add(item)
        return groups

    observations = item_ids(expected, "observation")
    bound = item_ids(matched, "observation")
    inputs = item_ids((key for key, value in values.items() if value is not None and key[4] != "n"), "input")
    found, unchecked, mismatches = set(), [], []
    counts_expected = 0
    for key in sorted(values):
        panel, series, _, item, quantity = key
        group = panel, series, item
        if quantity != "n" or group not in bindings._counts:
            continue
        found.add(group)
        counts_expected += 1
        sample_quantity, expected_n = bindings._counts[group]
        if expected_n is not None:
            if values[key] != expected_n:
                mismatches.append(f"{key}: TSV n={values[key]} does not match declared expected_n={expected_n}")
            continue
        sample_group = panel, series, sample_quantity
        if bound[sample_group] != observations[sample_group]:
            unchecked.append(key)
            continue
        actual = len(bound[sample_group] | inputs[sample_group])
        if values[key] != actual:
            mismatches.append(f"{key}: expected n={values[key]}, found {actual} distinct observation/input IDs")
    for key in sorted(bindings._counts.keys() - found):
        mismatches.append(f"{key}: no quantity=n record in the TSV")
    return counts_expected, unchecked, mismatches


def _mark_coverage(values, *, fig=None, bindings=None):
    expected = {key: value for key, value in values.items()
                if value is not None and key[2] not in _NON_DISPLAY_RECORDS and key[4] != "n"}
    missing_records = {key for key, value in values.items()
                       if value is None and key[2] not in _NON_DISPLAY_RECORDS}
    panel_types = defaultdict(set)
    for panel, _, record, _, _ in values:
        panel_types[panel].add(record)
    schematic_panels = {panel for panel, records in panel_types.items() if records == {"schematic"}}
    schematic_only = panel_types.keys() == schematic_panels

    display, has_drawable_geometry, has_visible_text = set(), False, False
    if fig is not None:
        if bindings is not None and bindings._marks:
            # Finalize layout and aspect before testing transformed marker footprints.
            fig.draw_without_rendering()
        display, has_drawable_geometry, has_visible_text = _display_inventory(fig, schematic_panels, bindings)

    bound, claimed_artists, checked, matched, missing_matched = set(), set(), set(), set(), set()
    mismatches, unsupported = [], []
    if bindings is not None:
        import numpy as np

        for binding in bindings._marks:
            artists = _binding_artists(binding.artist)
            claimed_artists.update(artists)
            bound.update(key for key in binding.keys if key in expected)
            for key in binding.keys:
                if key not in expected and key not in missing_records:
                    mismatches.append(f"{key}: no plotted numeric or missing record in the TSV")
            geometry = _binding_geometry(binding, artists) if artists and all(a in display for a in artists) else None
            if geometry is None:
                unsupported.append(f"{binding.keys[0]}: {type(binding.artist).__name__} / {binding.axis} "
                                   "has no supported visible encoding in this figure")
                continue
            coords, clipped = geometry
            if len(coords) != len(binding.keys):
                mismatches.append(f"{binding.keys[0]}: {len(binding.keys)} bound items for "
                                  f"{len(coords)} plotted elements; match their order and length")
                continue
            for key, coordinate, outside in zip(binding.keys, coords, clipped):
                if key not in expected and key not in missing_records:
                    continue
                actual = np.ma.asarray(coordinate, dtype=float).filled(np.nan)
                if key in missing_records:
                    if actual.size and np.isnan(actual).all():
                        missing_matched.add(key)
                    else:
                        shown = np.array2string(actual, threshold=5)
                        mismatches.append(f"{key}: expected NA on {binding.axis}, plotted {shown}")
                    continue
                checked.add(key)
                try:
                    target = float(expected[key])
                    if binding.transform is not None:
                        target = float(binding.transform(target))
                except (TypeError, ValueError, ArithmeticError) as exc:
                    mismatches.append(f"{key}: could not transform source value ({exc})")
                    continue
                if not (math.isfinite(target) and actual.size and np.isfinite(actual).all() and
                        (np.abs(actual - target) <= binding.atol + binding.rtol * abs(target)).all()):
                    shown = np.array2string(actual, threshold=5)
                    mismatches.append(f"{key}: expected {target:g} on {binding.axis}, plotted {shown}")
                elif outside:
                    mismatches.append(f"{key}: bound mark is clipped outside the axes view or has no drawable position")
                else:
                    matched.add(key)

    counts_expected, unchecked_counts, count_mismatches = _check_counts(values, expected, matched, bindings)
    mismatches.extend(count_mismatches)

    if fig is not None and expected and not (has_drawable_geometry or has_visible_text or mismatches):
        raise ValueError("Blank figure: numeric TSV records require a visible data-bearing artist or non-empty text")

    unbound_records = sorted(expected.keys() - bound)
    unbound_artists = sorted(_artist_label(artist) for artist in display - claimed_artists)
    if mismatches:
        status = "failed"
    elif bindings is None or not (bindings._marks or bindings._counts or schematic_only):
        status = "unverified"
    elif unbound_records or unbound_artists or unsupported or unchecked_counts or not (expected or schematic_only):
        status = "incomplete"
    else:
        status = "passed"
    return {
        "status": status, "expected": len(expected), "bound": len(bound), "checked": len(checked),
        "mismatched": len(mismatches), "unbound_records": len(unbound_records),
        "unbound_artists": len(unbound_artists), "unsupported": len(unsupported),
        "counts_expected": counts_expected, "counts_checked": counts_expected - len(unchecked_counts),
        "missing_checked": len(missing_matched), "verified_missing_record_keys": sorted(missing_matched),
        "mismatches": mismatches, "unbound_record_keys": unbound_records,
        "unbound_artist_labels": unbound_artists, "unsupported_bindings": unsupported,
        "unchecked_count_keys": unchecked_counts,
    }


def _enforce_mark_coverage(coverage, strict):
    status = coverage["status"]
    if status == "failed":
        raise ValueError("Mark-to-record mismatch: " + "; ".join(coverage["mismatches"][:5]))
    if status != "passed":
        message = (f"Mark-to-record coverage {status}: {coverage['checked']}/{coverage['expected']} checked; "
                   f"{coverage['unbound_records']} unbound records, {coverage['unbound_artists']} unbound artists, "
                   f"{coverage['unsupported']} unsupported bindings; "
                   f"{coverage['counts_checked']}/{coverage['counts_expected']} counts checked. "
                   "Supply FigureBindings for all plotted records and artists.")
        if strict:
            raise ValueError(message)
        coverage["warning"] = message
        warnings.warn(message, RuntimeWarning, stacklevel=3)


def _validate_pdf(path, *, preview=None, dpi=300):
    try:
        import pymupdf
    except ImportError:
        if preview is not None:
            raise ValueError("PyMuPDF is needed for the PDF preview; install it or use render_png=False") from None
        with path.open("rb") as stream:
            if not stream.read(8).startswith(b"%PDF-"):
                raise ValueError("Invalid PDF signature")
            stream.seek(max(0, path.stat().st_size - 1024))
            if not stream.read().rstrip().endswith(b"%%EOF"):
                raise ValueError("PDF missing EOF marker")
        return "unverified (PyMuPDF unavailable; signature and EOF only)"

    try:
        with pymupdf.open(path) as doc:
            if not doc.is_pdf or doc.is_repaired or doc.is_encrypted or doc.page_count < 1:
                raise ValueError("PDF must open cleanly and have at least one page")
            checked = set()
            for page in doc:
                for xref, _, font_type, name, *_ in page.get_fonts():
                    if font_type == "Type3":
                        raise ValueError(f"PDF page {page.number + 1}: Type 3 font {name!r}")
                    if xref not in checked:
                        if not xref or not doc.extract_font(xref)[-1]:
                            raise ValueError(f"PDF page {page.number + 1}: font {name!r} is not embedded")
                        checked.add(xref)
            if preview is not None:
                doc[0].get_pixmap(dpi=dpi, alpha=False).save(preview)
    except (OSError, ValueError):
        raise
    except Exception as exc:
        raise ValueError(f"Could not verify or render PDF {path.name}: {exc}") from exc
    return "passed (all page fonts embedded; no Type 3 fonts)"


_BBOX = re.compile(rb"^%%BoundingBox:[ \t]+(-?\d+)[ \t]+(-?\d+)[ \t]+(-?\d+)[ \t]+(-?\d+)[ \t]*$", re.M)
_EPS_FONT_TYPE = re.compile(rb"^[ \t]*/FontType[ \t]+(\d+)[ \t]+def\b", re.M)


def _validate_eps(path):
    data = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    header = data.partition(b"\n")[0]
    if not re.fullmatch(rb"%!PS-Adobe-[\d.]+[ \t]+EPSF-[\d.]+[ \t]*", header):
        raise ValueError("EPS requires a %!PS-Adobe EPSF header")
    box = _BBOX.search(data)
    if not box:
        raise ValueError("EPS requires a numeric %%BoundingBox")
    left, bottom, right, top = map(int, box.groups())
    if left >= right or bottom >= top:
        raise ValueError("EPS %%BoundingBox must have positive width and height")
    if data.rstrip().rsplit(b"\n", 1)[-1] != b"%%EOF":
        raise ValueError("EPS requires a final %%EOF marker")
    font_types = set(_EPS_FONT_TYPE.findall(data))
    if font_types - {b"42"}:
        raise ValueError("EPS font headers must declare Type 42 fonts")
    if not font_types and re.search(rb"\b(?:selectfont|findfont|glyphshow)[ \t]*$", data, re.M):
        raise ValueError("EPS references fonts but has no Type 42 font headers")
    return "passed (Type 42 font headers)" if font_types else "passed (no font headers)"


def _compare_pdf_eps_visual(pdf_path, eps_path, *, dpi=150, gs_bin=None):
    """Compare PDF page 1 and cropped EPS at the same raster resolution."""
    gs = gs_bin or shutil.which("gs")
    if not gs:
        return "untested (Ghostscript unavailable)", None
    try:
        import pymupdf
    except ImportError:
        return "untested (Ghostscript unavailable)", None
    import numpy as np

    with TemporaryDirectory(prefix="convey-eps-") as temp:
        png = Path(temp) / "eps.png"
        try:
            subprocess.run([
                gs, "-dSAFER", "-dBATCH", "-dNOPAUSE", "-dEPSCrop", "-sDEVICE=png16m",
                "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4", f"-r{dpi}",
                f"-sOutputFile={png}", str(Path(eps_path).resolve()),
            ], check=True, capture_output=True, text=True, timeout=60)
            eps_pix = pymupdf.Pixmap(png)
            if eps_pix.colorspace != pymupdf.csRGB or eps_pix.alpha:
                eps_pix = pymupdf.Pixmap(pymupdf.csRGB, eps_pix)
                if eps_pix.alpha:
                    eps_pix = pymupdf.Pixmap(eps_pix, 0)
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"Ghostscript could not render EPS: {exc.stderr.strip()}") from exc
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            raise ValueError(f"Ghostscript could not render EPS: {exc}") from exc

    with pymupdf.open(pdf_path) as pdf:
        pdf_pix = pdf[0].get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB, alpha=False)
    if abs(pdf_pix.width - eps_pix.width) > 2 or abs(pdf_pix.height - eps_pix.height) > 2:
        raise ValueError(f"EPS visual mismatch: PDF raster is {pdf_pix.width}x{pdf_pix.height}, "
                         f"EPS raster is {eps_pix.width}x{eps_pix.height}")

    height, width = min(pdf_pix.height, eps_pix.height), min(pdf_pix.width, eps_pix.width)

    def pixels(pix):
        return np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)[:height, :width]

    pdf_rgb, eps_rgb = pixels(pdf_pix), pixels(eps_pix)
    diff = np.abs(pdf_rgb.astype(np.int16) - eps_rgb)
    mean_diff = float(diff.mean() / 255)
    diff_frac = float((diff.max(axis=2) > 25).mean())

    # Page averages can miss a local defect. Look for clusters of strong
    # differences that cannot be explained by a one-pixel edge displacement.
    def outside_neighborhood(left, right):
        padded = np.pad(right, ((1, 1), (1, 1), (0, 0)), mode="edge")
        low, high = right.copy(), right.copy()
        for y in range(3):
            for x in range(3):
                neighbors = padded[y:y + height, x:x + width]
                np.minimum(low, neighbors, out=low)
                np.maximum(high, neighbors, out=high)
        return ((left.astype(np.int16) - high > 60) | (low.astype(np.int16) - left > 60)).any(axis=2)

    residual = outside_neighborhood(pdf_rgb, eps_rgb) | outside_neighborhood(eps_rgb, pdf_rgb)

    def differing_region(h, w):
        rows, cols = height - h + 1, width - w + 1
        if rows <= 0 or cols <= 0:
            return False
        region = residual[:rows, :cols].copy()
        for y in range(h):
            for x in range(w):
                region &= residual[y:y + rows, x:x + cols]
        return bool(region.any())

    # Ignore isolated antialiasing differences, but detect a lost dot or line
    # even when the changed pixels are a small fraction of the whole figure.
    local_diff = differing_region(3, 3) or differing_region(1, 16) or differing_region(16, 1)
    metrics = f"mean_diff={mean_diff:.4f}, diff_frac={diff_frac:.4f}"
    if mean_diff > 0.025 or diff_frac > 0.08 or local_diff:
        detail = "; local region differs" if local_diff else ""
        raise ValueError(f"EPS visual mismatch ({metrics}{detail})")
    return f"passed ({metrics})", {"mean_diff": mean_diff, "diff_frac": diff_frac}


def _files(stem):
    stem = Path(stem)
    return {ext: stem.with_name(f"{stem.name}.{ext}") for ext in ("pdf", "eps", "tsv", "png")}


def _validate_package(paths, panels, coverage, *, preview=None, dpi=300, require_eps_visual=False):
    gs = shutil.which("gs")
    if require_eps_visual and not gs:
        raise ValueError("Ghostscript (gs) is required for EPS visual verification")
    pdf = _validate_pdf(paths["pdf"], preview=preview, dpi=dpi)
    eps = _validate_eps(paths["eps"])
    visual, metrics = _compare_pdf_eps_visual(paths["pdf"], paths["eps"], gs_bin=gs)
    if require_eps_visual and metrics is None:
        raise ValueError("PyMuPDF is required for EPS visual verification")
    return {
        "panel_completeness": "passed" if panels is not None else "unverified (no --panels supplied)",
        "tsv_structure": "passed",
        "pdf_structure": pdf,
        "eps_structure": eps,
        "eps_visual_check": visual,
        "eps_visual_metrics": metrics,
        "mark_to_record_status": coverage["status"],
        "mark_to_record": coverage,
    }


def validate_package(stem, declared_panels=None, *, require_eps_visual=False, strict=False):
    """Check an existing package. Files alone cannot certify live mark fidelity."""
    if strict:
        raise ValueError("Strict mark-to-record fidelity cannot be certified from files alone; "
                         "use export_figure() with a live Matplotlib figure and FigureBindings")
    panels = None if declared_panels is None else _panel_ids(declared_panels)
    paths = _files(stem)
    values = _validate_tsv(paths["tsv"], panels)
    coverage = _mark_coverage(values)
    coverage["warning"] = "Mark-to-record fidelity cannot be certified from files alone"
    return _validate_package(paths, panels, coverage, require_eps_visual=require_eps_visual)


def check_layout_collisions(fig, *, bbox_inches=None):
    """Check rendered text for label collisions, spine crossings, clipping and rotated arrows.

    Issue records contain the offending text verbatim. A tight export can
    expand its canvas, so only the canvas-edge check is skipped for ``"tight"``.
    """
    import matplotlib as mpl
    from matplotlib.axis import Axis
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.colors import to_rgba
    from matplotlib.text import Annotation, Text
    from matplotlib.transforms import Bbox, BboxBase

    if bbox_inches is None:
        bbox_inches = mpl.rcParams["savefig.bbox"]
    canvas = fig.canvas
    try:
        # Vector-only and bare Figure canvases do not expose a live renderer.
        if not hasattr(fig.canvas, "get_renderer"):
            FigureCanvasAgg(fig)
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()

        texts, spines = [], []

        def fully_clipped(artist, box):
            if not artist.get_clip_on():
                return False
            clip_box = artist.get_clip_box()
            if clip_box is not None:
                box = Bbox.intersection(box, clip_box)
                if box is None or box.width == 0 or box.height == 0:
                    return True
            clip_path = artist.get_clip_path()
            return (clip_path is not None
                    and not clip_path.get_fully_transformed_path().intersects_bbox(box))

        def collect(artist):
            if not artist.get_visible():
                return
            if isinstance(artist, Text):
                text = artist.get_text()
                if (not text.strip() or to_rgba(artist.get_color(), artist.get_alpha())[3] == 0
                        or (isinstance(artist, Annotation) and not artist._check_xy(renderer))):
                    return
                # Annotation.get_window_extent includes its leader line, not just the text.
                box = Text.get_window_extent(artist, renderer)
                if all(map(math.isfinite, box.extents)) and not fully_clipped(artist, box):
                    texts.append((text, box, artist.get_rotation()))
                return
            if isinstance(artist, Axis):
                if artist.axes.axison:
                    # get_ticklabels() includes nominally visible ticks outside the view.
                    for tick in artist._update_ticks():
                        collect(tick.label1)
                        collect(tick.label2)
                    collect(artist.label)
                    collect(artist.offsetText)
                return
            if hasattr(artist, "spines") and artist.axison and artist.get_frame_on():
                axes_index = len(spines) + 1
                spines.append([(axes_index, side, spine.get_path().transformed(spine.get_transform()))
                               for side, spine in artist.spines.items() if spine.get_visible()])
            for child in artist.get_children():
                collect(child)

        collect(fig)
        edges = (bbox_inches.transformed(fig.dpi_scale_trans) if isinstance(bbox_inches, BboxBase)
                 else fig.bbox)
        report = {"text_overlaps": [], "spine_crossings": [], "canvas_clips": [], "rotated_arrows": []}
        for i, (text, box, rotation) in enumerate(texts):
            for other_text, other_box, _ in texts[i + 1:]:
                dx = min(box.x1, other_box.x1) - max(box.x0, other_box.x0)
                dy = min(box.y1, other_box.y1) - max(box.y0, other_box.y0)
                if dx > 1 and dy > 1:
                    report["text_overlaps"].append({"text": text, "other_text": other_text})
            if box.width > 1 and box.height > 1:
                # Use the spine path itself (no tick padding or empty corners of
                # a curved spine's bounding box). Require >0.5 px of penetration.
                inner = Bbox.from_extents(box.x0 + 0.5, box.y0 + 0.5, box.x1 - 0.5, box.y1 - 0.5)
                for axes_spines in spines:
                    for axes_index, side, path in axes_spines:
                        if path.intersects_bbox(inner, filled=False):
                            report["spine_crossings"].append({"text": text, "axes": axes_index, "spine": side})
            if bbox_inches != "tight":
                clipped = [side for side, distance in (("left", edges.x0 - box.x0),
                           ("right", box.x1 - edges.x1), ("bottom", edges.y0 - box.y0),
                           ("top", box.y1 - edges.y1)) if distance > 1]
                if clipped:
                    report["canvas_clips"].append({"text": text, "edges": clipped})
            if rotation % 360 != 0 and any(glyph in text for glyph in "↑↓←→▲▼"):
                report["rotated_arrows"].append({"text": text, "rotation": rotation})
        return {"status": "failed" if any(report.values()) else "passed", **report}
    finally:
        if fig.canvas is not canvas:
            fig.set_canvas(canvas)


def _layout_issue_message(report):
    counts = ", ".join(f"{kind}={len(issues)}" for kind, issues in report.items() if kind != "status")
    texts = dict.fromkeys(issue[key] for kind, issues in report.items() if kind != "status"
                         for issue in issues for key in ("text", "other_text") if key in issue)
    return f"Figure layout check failed ({counts}): " + ", ".join(map(repr, texts))


def export_figure(fig, stem, rows, declared_panels, *, render_png=True, dpi=300,
                  bindings=None, strict=False, bbox_inches=None, require_eps_visual=False,
                  strict_layout=False):
    """Stage, check and publish the package; return structure, fidelity and layout checks.

    Strict mode requires complete mark-to-record coverage. With or without
    strict mode, a confirmed mismatch aborts publication. Layout problems warn
    by default; use ``strict_layout=True`` to reject publication instead.
    Individual files are replaced atomically; use one exporter per stem at a time.
    """
    import matplotlib as mpl

    panels = _panel_ids(declared_panels)
    paths = _files(stem)
    extensions = ("pdf", "eps", "tsv", "png") if render_png else ("pdf", "eps", "tsv")
    for ext in extensions:
        if paths[ext].is_dir():
            raise IsADirectoryError(paths[ext])
    rasterized_axes = _reject_partial_alpha(fig)
    layout_report = check_layout_collisions(fig, bbox_inches=bbox_inches)
    if layout_report["status"] != "passed":
        message = _layout_issue_message(layout_report)
        if strict_layout:
            raise ValueError(message)
        warnings.warn(message, RuntimeWarning, stacklevel=2)
    parent = paths["pdf"].parent
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=parent, prefix=".convey-figure-") as staging:
        staged = {ext: Path(staging) / path.name for ext, path in paths.items()}
        _write_tsv(staged["tsv"], rows)
        values = _validate_tsv(staged["tsv"], panels)
        coverage = _mark_coverage(values, fig=fig, bindings=bindings)
        _enforce_mark_coverage(coverage, strict)
        with mpl.rc_context({
            "pdf.fonttype": 42, "pdf.use14corefonts": False,
            "ps.fonttype": 42, "ps.useafm": False, "ps.usedistiller": None,
        }):
            for ext in ("pdf", "eps"):
                fig.savefig(staged[ext], format=ext, dpi=dpi, transparent=False, bbox_inches=bbox_inches)
        # Matplotlib's native EPS writer does not emit a DSC EOF marker.
        with staged["eps"].open("r+b") as stream:
            size = stream.seek(0, os.SEEK_END)
            stream.seek(max(0, size - 32))
            if not stream.read().rstrip().endswith(b"\n%%EOF"):
                stream.write(b"\n%%EOF\n")
        report = _validate_package(staged, panels, coverage, preview=staged["png"] if render_png else None,
                                   dpi=dpi, require_eps_visual=require_eps_visual)
        report["rasterized_axes"] = rasterized_axes
        report["layout_check"] = layout_report
        for ext in extensions:
            os.replace(staged[ext], paths[ext])
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--validate", required=True, metavar="STEM", help="check an existing package")
    parser.add_argument("--panels", metavar="A,B", help="comma-separated expected panel IDs")
    parser.add_argument("--strict", action="store_true",
                        help="require live mark-to-record verification (not available for existing files)")
    parser.add_argument("--require-eps-visual", action="store_true", help="require the Ghostscript visual check")
    args = parser.parse_args(argv)
    try:
        report = validate_package(args.validate, args.panels, strict=args.strict,
                                  require_eps_visual=args.require_eps_visual)
    except (ValueError, OSError, csv.Error) as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        return 1
    for key, value in report.items():
        print(f"{key}: {value!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
