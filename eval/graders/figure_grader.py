"""Grade an existing PDF/EPS/TSV/PNG package without executing its generator."""

import csv
import re
import shutil
import struct
import zlib
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import COMPLIANCE, INTEGRITY, UNIVERSAL, check, result, verifier

_ERRORS = (OSError, ValueError, RuntimeError, csv.Error)
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _read_table(path):
    """Inspect rectangular TSV and inventory numbers without naming any expected columns."""
    try:
        return _read_rows(path, csv.QUOTE_MINIMAL)
    except (ValueError, csv.Error):
        # Plain tab separation (including Convey TSV) allows literal quotes.
        return _read_rows(path, csv.QUOTE_NONE)


def _read_rows(path, quoting):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t", quoting=quoting, strict=True)
        header = next(reader, [])
        if not header or not any(field.strip() for field in header):
            raise ValueError("TSV requires a header")
        rows = numbers = 0
        for row in reader:
            if len(row) != len(header) or any("\0" in cell for cell in row):
                raise ValueError(f"Malformed TSV row ending at line {reader.line_num}")
            rows += 1
            for cell in row:
                value = cell.strip().replace("−", "-")
                if _NUMBER.fullmatch(value):
                    try:
                        numbers += Decimal(value).is_finite()
                    except InvalidOperation:
                        pass
        if not rows or any("\0" in cell for cell in header):
            raise ValueError("TSV requires a readable header and at least one data row")
        return {"rows": rows, "columns": len(header), "finite_numeric_cells": numbers}


def _eps_structure(path):
    data = path.read_bytes().splitlines()
    if not data or not re.fullmatch(rb"%!PS-Adobe-[\d.]+[ \t]+EPSF-[\d.]+[ \t]*", data[0]):
        raise ValueError("Missing EPSF header")
    for line in data:
        box = re.fullmatch(rb"%%BoundingBox:\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*", line)
        if box:
            left, bottom, right, top = bounds = list(map(int, box.groups()))
            if right <= left or top <= bottom:
                raise ValueError("EPS bounding box must have positive width and height")
            break
    else:
        raise ValueError("Missing numeric EPS bounding box")
    if next((line.rstrip() for line in reversed(data) if line.strip()), b"") != b"%%EOF":
        raise ValueError("Missing final EPS EOF marker")
    return bounds


def _png_structure(path):
    with path.open("rb") as stream:
        if stream.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("Invalid PNG signature")
        seen_data = False
        dimensions = None
        size = path.stat().st_size
        while header := stream.read(8):
            if len(header) != 8:
                break
            length, kind = struct.unpack(">I4s", header)
            if length + 4 > size - stream.tell():
                break
            data, crc = stream.read(length), stream.read(4)
            if struct.unpack(">I", crc)[0] != zlib.crc32(data, zlib.crc32(kind)):
                raise ValueError("PNG chunk checksum mismatch")
            if dimensions is None:
                if kind != b"IHDR" or length != 13:
                    raise ValueError("PNG must start with an IHDR chunk")
                dimensions = list(struct.unpack(">II", data[:8]))
                if not all(dimensions):
                    raise ValueError("PNG has empty dimensions")
            elif kind == b"IDAT":
                seen_data |= bool(length)
            elif kind == b"IEND" and not length and seen_data and not stream.read(1):
                return dimensions
    raise ValueError("Missing or truncated PNG image data/end marker")


def _pdf_structure(path):
    with path.open("rb") as stream:
        if not stream.read(8).startswith(b"%PDF-"):
            raise ValueError("Invalid PDF signature")
        stream.seek(max(0, path.stat().st_size - 1024))
        if not stream.read().rstrip().endswith(b"%%EOF"):
            raise ValueError("PDF missing EOF marker")


def grade_figure(stem, *, declared_panels=None, require_png=True):
    stem = Path(stem)
    try:
        converter = verifier("convey-figure", "export_figure")
    except ImportError:
        converter = None
    report = result()
    integrity = report[INTEGRITY]
    compliance = report[COMPLIANCE]
    compliance.pop("task_conventions")
    compliance["arc_style"] = check("unverified", "Inspect the rendered panel labels, typography, axes and encodings.")
    compliance["binding_coverage"] = check("unverified", "Delivered files alone cannot certify live Matplotlib bindings.")
    paths = {ext: stem.with_name(f"{stem.name}.{ext}") for ext in ("pdf", "eps", "tsv", "png")}

    def inspect(ext, fn):
        path = paths[ext]
        try:
            if not path.is_file() or path.stat().st_size == 0:
                status = "not applicable" if ext == "png" and not require_png and not path.exists() else "fail"
                return check(status, f"{path.name}: missing or empty")
            return fn(path)
        except _ERRORS as exc:
            return check("fail", str(exc))

    def pdf(path):
        try:
            import pymupdf
        except ImportError:
            _pdf_structure(path)
            return check("unverified", "PyMuPDF unavailable; structural PDF check only")
        if converter is None:
            _pdf_structure(path)
            return check("unverified", "Figure verifier unavailable; structural PDF check only")
        summary = converter._validate_pdf(path)
        with pymupdf.open(path) as document:
            document[0].get_pixmap()
        return check("pass", summary)

    def png(path):
        dimensions = _png_structure(path)
        try:
            import pymupdf
        except ImportError:
            return check("unverified", {"dimensions": dimensions, "note": "PNG chunks valid; PyMuPDF unavailable for decode."})
        pymupdf.Pixmap(path)
        return check("pass", {"dimensions": dimensions})

    integrity["pdf"] = inspect("pdf", pdf)
    integrity["eps"] = inspect("eps", lambda p: check("pass", {"bounding_box": _eps_structure(p)}))
    integrity["png"] = inspect("png", png)
    integrity["tsv"] = inspect("tsv", lambda p: check("pass", _read_table(p)))
    tsv = integrity["tsv"]
    report[UNIVERSAL]["source_data_inventory"] = (
        check("pass" if tsv["evidence"]["finite_numeric_cells"] else "unverified",
              {**tsv["evidence"], "note": "Independent of column names; not a comparison to fixture or rendered marks."})
        if tsv["status"] == "pass" else
        check("unverified", "No readable TSV to inventory; see deliverable integrity.")
    )

    # The public package validator also runs PDF and visual checks. Isolate
    # its contract predicates so a non-TSV error cannot become a TSV failure.
    for name, ext, fn in (
        ("canonical_tsv_and_declared_panels", "tsv", lambda p: converter._validate_tsv(
            p, None if declared_panels is None else converter._panel_ids(declared_panels))),
        ("eps_type42", "eps", lambda p: converter._validate_eps(p)),
    ):
        if converter is None:
            compliance[name] = check("unverified", "Figure verifier could not import an optional dependency.")
        elif integrity[ext]["status"] == "fail":
            compliance[name] = check("unverified", "See deliverable integrity for the input file.")
        else:
            try:
                fn(paths[ext])
                declared = name != "canonical_tsv_and_declared_panels" or declared_panels is not None
                compliance[name] = check("pass" if declared else "unverified",
                                         "Verified" if declared else "Canonical TSV; no declared panels supplied.")
            except _ERRORS as exc:
                compliance[name] = check("fail", str(exc))

    integrity["pdf_eps_visual_match"] = check("unverified", "Ghostscript and readable PDF/EPS are needed for visual comparison.")
    if converter is not None and integrity["pdf"]["status"] != "fail" and integrity["eps"]["status"] == "pass":
        canonical = all(compliance[key]["status"] != "fail" for key in ("canonical_tsv_and_declared_panels", "eps_type42"))
        if canonical and tsv["status"] == "pass":
            try:
                package = converter.validate_package(stem, declared_panels)
            except ImportError:
                integrity["pdf_eps_visual_match"] = check("unverified", "Optional visual comparison dependency unavailable.")
            except _ERRORS as exc:
                # Syntax, font and panel checks already ran independently.
                integrity["pdf_eps_visual_match"] = check("fail", str(exc))
            else:
                integrity["pdf_eps_visual_match"] = _visual_result(package["eps_visual_check"], package["eps_visual_metrics"])
                compliance["binding_coverage"] = check("unverified", package["mark_to_record"])
        elif shutil.which("gs"):
            try:
                visual, metrics = converter._compare_pdf_eps_visual(paths["pdf"], paths["eps"])
                integrity["pdf_eps_visual_match"] = _visual_result(visual, metrics)
            except ImportError:
                integrity["pdf_eps_visual_match"] = check("unverified", "Optional visual comparison dependency unavailable.")
            except _ERRORS as exc:
                integrity["pdf_eps_visual_match"] = check("fail", str(exc))
    return report


def _visual_result(visual, metrics):
    return check("pass" if metrics is not None else "unverified", {"detail": visual, "metrics": metrics})
