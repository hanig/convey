"""Export matching PDF, EPS, and source-data TSV from a Matplotlib figure.

Pass an iterable of row mappings with the keys, in TSV order: panel, series,
record, item, quantity, value, unit, note. Use the values passed to the plot,
not values inferred from rendered marks. Unit and note can be empty. Summary
series need a companion quantity=n row. Use value=NA, note=missing for missing
values, and record=schematic, quantity=none, value=NA, note=no numerical values
for conceptual panels. Pass the panel IDs explicitly, e.g. ("A", "B").

Matplotlib is required for export; PyMuPDF verifies PDF fonts and renders the
PDF preview. Without PyMuPDF, opt out of the preview with render_png=False and
use a separate PDF renderer and font inspection tool. Validation then reports
PDF verification as incomplete. EPS validation is structural only.
"""

import argparse
import csv
import os
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

COLUMNS = ("panel", "series", "record", "item", "quantity", "value", "unit", "note")
RECORDS = frozenset(("observation", "summary", "interval", "reference", "annotation",
                     "stat", "cell", "schematic"))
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


def _has_partial_alpha(alpha):
    if alpha is None:
        return False
    # Alpha is a scalar or a Matplotlib-provided array (e.g. a collection or image).
    if hasattr(alpha, "shape"):
        return bool(((0 < alpha) & (alpha < 1)).any())
    return 0 < alpha < 1


def _reject_partial_alpha(fig):
    from matplotlib.collections import Collection
    from matplotlib.colors import to_rgba
    from matplotlib.image import AxesImage, BboxImage, FigureImage
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.text import Annotation, Text

    def check(artist, alpha):
        if _has_partial_alpha(alpha):
            raise ValueError(
                f"Partial transparency on {type(artist).__name__} cannot be exported to EPS; "
                "use an opaque color or tint()."
            )

    pending = [fig]
    while pending:
        artist = pending.pop()
        if not artist.get_visible():
            continue
        pending.extend(artist.get_children())
        is_image = isinstance(artist, (AxesImage, BboxImage, FigureImage))
        if not is_image and not isinstance(artist, (Line2D, Patch, Collection, Text)):
            continue
        if isinstance(artist, Text):
            # The background and arrow paint independently of the text's alpha.
            if artist.get_bbox_patch() is not None:
                pending.append(artist.get_bbox_patch())
            if isinstance(artist, Annotation) and artist.arrow_patch is not None:
                pending.append(artist.arrow_patch)
        alpha = artist.get_alpha()
        check(artist, alpha)
        # Scalar zero overrides vector colors; EPS images can still render opaquely.
        if not is_image and getattr(alpha, "ndim", 0) == 0 and alpha == 0:
            continue
        if isinstance(artist, Line2D):
            for color in (artist.get_color(), artist.get_gapcolor(), artist.get_markerfacecolor(),
                          artist.get_markerfacecoloralt(), artist.get_markeredgecolor()):
                if color is not None:
                    check(artist, to_rgba(color)[3])
        elif isinstance(artist, Collection):
            # Scatter/meshes may not yet have resolved the colors from their scalar data.
            artist.update_scalarmappable()
            for rgba in (artist.get_facecolors(), artist.get_edgecolors()):
                check(artist, rgba[..., 3])
        elif isinstance(artist, Patch):
            for color in (artist.get_facecolor(), artist.get_edgecolor()):
                check(artist, color[3])
            if artist.get_hatch():
                check(artist, artist.get_hatchcolor()[3])
        elif isinstance(artist, Text):
            check(artist, to_rgba(artist.get_color())[3])
        else:
            data = artist.get_array()
            if data is not None:
                check(artist, artist.to_rgba(data)[..., 3])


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


def _files(stem):
    stem = Path(stem)
    return {ext: stem.with_name(f"{stem.name}.{ext}") for ext in ("pdf", "eps", "tsv", "png")}


def _validate_package(paths, panels, *, preview=None, dpi=300):
    _validate_tsv(paths["tsv"], panels)
    pdf = _validate_pdf(paths["pdf"], preview=preview, dpi=dpi)
    eps = _validate_eps(paths["eps"])
    return {
        "panel_completeness": "passed" if panels is not None else "unverified (no --panels supplied)",
        "tsv_structure": "passed",
        "pdf_structure": pdf,
        "eps_structure": eps,
        "eps_visual_check": "untested",
    }


def validate_package(stem, declared_panels=None):
    """Check an existing package; only explicit panel IDs can establish completeness."""
    panels = None if declared_panels is None else _panel_ids(declared_panels)
    return _validate_package(_files(stem), panels)


def export_figure(fig, stem, rows, declared_panels, *, render_png=True, dpi=300):
    """Stage and validate all outputs before replacing each destination atomically.

    Returns the structural validation report, not a visual review. Individual
    files are atomically replaced on the same filesystem; this is not a
    multi-file filesystem transaction. Use one exporter per stem at a time.
    """
    import matplotlib as mpl

    panels = _panel_ids(declared_panels)
    paths = _files(stem)
    extensions = ("pdf", "eps", "tsv", "png") if render_png else ("pdf", "eps", "tsv")
    for ext in extensions:
        if paths[ext].is_dir():
            raise IsADirectoryError(paths[ext])
    _reject_partial_alpha(fig)
    parent = paths["pdf"].parent
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=parent, prefix=".convey-figure-") as staging:
        staged = {ext: Path(staging) / path.name for ext, path in paths.items()}
        _write_tsv(staged["tsv"], rows)
        with mpl.rc_context({
            "pdf.fonttype": 42, "pdf.use14corefonts": False,
            "ps.fonttype": 42, "ps.useafm": False, "ps.usedistiller": None,
        }):
            for ext in ("pdf", "eps"):
                fig.savefig(staged[ext], format=ext, dpi=dpi, transparent=False)
        # Matplotlib's native EPS writer does not emit a DSC EOF marker.
        with staged["eps"].open("r+b") as stream:
            size = stream.seek(0, os.SEEK_END)
            stream.seek(max(0, size - 32))
            if not stream.read().rstrip().endswith(b"\n%%EOF"):
                stream.write(b"\n%%EOF\n")
        report = _validate_package(staged, panels, preview=staged["png"] if render_png else None, dpi=dpi)
        for ext in extensions:
            os.replace(staged[ext], paths[ext])
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--validate", required=True, metavar="STEM", help="check an existing package")
    parser.add_argument("--panels", metavar="A,B", help="comma-separated expected panel IDs")
    args = parser.parse_args(argv)
    try:
        report = validate_package(args.validate, args.panels)
    except (ValueError, OSError, csv.Error) as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        return 1
    for key, value in report.items():
        print(f"{key}: {value!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
