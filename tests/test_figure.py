"""Regression tests for the separately installable publication-figure skill."""

import csv
import importlib.util
import math
import os
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib as mpl
import numpy as np

mpl.use("Agg")

import pytest
from matplotlib import patheffects, pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.image import BboxImage
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle
from matplotlib.transforms import Bbox

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "convey-figure"
SCRIPTS = SKILL / "scripts"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


arc = load_script("arc_style")
export = load_script("export_figure")


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def row(panel="B", series="method", record="summary", item="dataset", quantity="mean",
        value=0.78, unit="fraction", note=""):
    return dict(zip(export.COLUMNS, (panel, series, record, item, quantity, value, unit, note)))


def schematic():
    return row("A", "workflow", "schematic", "overview", "none", "NA", "", "no numerical values")


def data_rows():
    return [
        schematic(), row(), row(record="stat", quantity="n", value=40, unit="samples"),
        row(record="interval", quantity="ci_low", value="0.690", note="95% CI"),
        row(record="interval", quantity="ci_high", value="0.87", note="95% CI"),
        row(record="reference", item="chance", quantity="reference", value="0.5"),
        row(record="observation", item="absent", quantity="y", value="NA", note="missing"),
    ]


def figure_package(stem, *, preview=True):
    with arc.arc_style_context():
        fig, (a, b) = plt.subplots(1, 2, figsize=(4.8, 2.2), layout="constrained")
        a.set_axis_off()
        center_y = 0.48
        for left, label, swatch in ((0.08, "Input", "sky"), (0.59, "Score", "sage")):
            a.add_patch(FancyBboxPatch((left, center_y - 0.13), 0.33, 0.26,
                                       boxstyle="round,pad=0.015", facecolor=arc.ARC_PASTELS[swatch],
                                       edgecolor="none", transform=a.transAxes))
            a.text(left + 0.165, center_y, label, ha="center", va="center", transform=a.transAxes)
        a.annotate("", (0.57, center_y), (0.43, center_y), xycoords="axes fraction",
                   arrowprops={"arrowstyle": "->", "color": arc.ARC_PALETTE["connector_grey"]})
        b.errorbar([0], [0.78], yerr=[[0.09], [0.09]], fmt="o", capsize=3,
                   color=arc.ARC_PALETTE["focal_blue"][0])
        b.axhline(0.5, color=arc.ARC_PALETTE["muted_baselines"][0], ls="--", lw=0.75)
        b.set(xlim=(-0.5, 0.5), ylim=(0.4, 1.0), xticks=[0], xticklabels=["Method"], ylabel="Score (fraction)")
        arc.add_panel_label(a, "A")
        arc.add_panel_label(b, "B")
        with pytest.warns(RuntimeWarning, match="Mark-to-record coverage unverified"):
            return export.export_figure(fig, stem, data_rows(), ("A", "B"), render_png=preview, dpi=120)


def test_arc_palettes_match_contract():
    def palette_rows(text, heading):
        _, match, section = text.partition(f"\n## {heading}\n")
        assert match, f"Missing palette section: {heading}"
        for line in section.split("\n## ", 1)[0].splitlines():
            if line.startswith("|") and (values := re.findall(r"`(#[0-9A-F]{6})`", line)):
                yield line.split("|")[1].strip(), tuple(values)

    def nature_swatches(rows):
        swatches = {}
        for role, values in rows:
            names = re.findall(r"`([A-Z_]+)`", role)
            for name, value in zip(names, values, strict=True):
                assert swatches.setdefault(name.lower(), value) == value
        return swatches

    contract = (ROOT / "docs/contracts.md").read_text(encoding="utf-8")
    style = (SKILL / "references/arc-style.md").read_text(encoding="utf-8")
    assert nature_swatches(palette_rows(contract, "Nature publication figure palette")) == arc.NATURE_PALETTE
    assert nature_swatches(palette_rows(style, "§1 Identity colors")) == arc.NATURE_PALETTE

    rows_by_role = dict(palette_rows(contract, "Canonical Arc palette"))
    assert arc.ARC_SEQUENTIAL_TEAL_NAVY == rows_by_role.pop("Sequential teal-to-navy ramp")
    measured = {}
    for role, values in rows_by_role.items():
        if role.startswith("Pastel schematic container — "):
            key = role.split(" — ", 1)[1].replace(" ", "_")
            measured[key] = values[0]
    assert arc.ARC_PASTELS == measured
    palette = {
        role.lower().replace("-", "_").replace(" ", "_"): values if len(values) > 1 else values[0]
        for role, values in rows_by_role.items() if not role.startswith("Pastel schematic container")
    }
    assert arc.ARC_PALETTE == palette


@pytest.mark.parametrize(
    "anchors",
    [
        ("umap", "1:1", "centroid", "area", "20/50/80%", "colorbar"),
        ("steps-post", "number at risk", "cox", "hr = 1.0", "hr (95% ci)"),
        ("sensitivity", "blues", "cividis", "cell", "4.5:1"),
        ("clip", "exon/intron/utr", "shannon", "vector glyphs", "bits"),
        ("off-diagonal", "pseudotime", "diverging", "module strip"),
    ],
    ids=["single-cell", "survival", "sensitivity", "locus-motif", "matrix-trajectory"],
)
def test_extended_archetype_recipes(anchors):
    style = (SKILL / "references/arc-style.md").read_text(encoding="utf-8").casefold()
    _, heading, recipes = style.partition("## extended archetype recipes\n")
    assert heading
    assert "references/arc-style.md#extended-archetype-recipes" in (
        SKILL / "SKILL.md"
    ).read_text(encoding="utf-8")
    recipes = " ".join(recipes.split("\n## ", 1)[0].split())
    for anchor in anchors:
        assert anchor in recipes, anchor


def test_tint_is_opaque_and_bounded():
    assert arc.tint("#00589D", 0) == "#00589D"
    assert arc.tint("#00589D", 1) == "#FFFFFF"
    assert arc.tint("#00589D", 0.5) == "#80ACCE"
    for invalid in (-0.01, 1.01, float("nan")):
        with pytest.raises(ValueError, match="between 0 and 1"):
            arc.tint("#00589D", invalid)


@pytest.mark.parametrize("context", [arc.apply_nature_style, arc.arc_style_context])
def test_arc_context_and_helpers_are_local(context):
    previous = mpl.rcParams.copy()
    with context():
        for key, expected in {
            "pdf.fonttype": 42, "ps.fonttype": 42, "pdf.use14corefonts": False,
            "ps.useafm": False, "text.usetex": False, "font.family": ["sans-serif"],
            "font.size": 7, "axes.labelsize": 7, "axes.titlesize": 7, "axes.titleweight": "normal",
            "legend.fontsize": 6, "xtick.labelsize": 5, "ytick.labelsize": 5,
            "axes.xmargin": 0.04, "axes.ymargin": 0.04, "axes.grid": False,
            "savefig.facecolor": "white", "savefig.transparent": False,
            "legend.frameon": False, "legend.framealpha": 1,
        }.items():
            assert mpl.rcParams[key] == expected
        fig, ax = plt.subplots()
        assert fig.patch.get_facecolor() == ax.patch.get_facecolor() == (1, 1, 1, 1)
        assert all(spine.get_visible() and spine.get_linewidth() == 0.6 for spine in ax.spines.values())
        for axis in (ax.xaxis, ax.yaxis):
            tick = axis.get_major_ticks()[0].tick1line
            assert tick.get_markersize() == 3 and tick.get_markeredgewidth() == 0.6
        arc.despine(ax)
        assert all(not ax.spines[side].get_visible() for side in ("top", "right"))
        ax.grid(True, which="both")
        arc.closed_box(ax, lw=0.8)
        assert all(spine.get_visible() and spine.get_linewidth() == 0.8 for spine in ax.spines.values())
        assert all(spine.get_edgecolor() == mpl.colors.to_rgba(arc.ARC_PALETTE["primary_ink"])
                   for spine in ax.spines.values())
        assert not any(line.get_visible() for line in ax.get_xgridlines() + ax.get_ygridlines())
        assert ax.xaxis.get_tick_params()["direction"] == ax.yaxis.get_tick_params()["direction"] == "out"
        assert not ax.xaxis.get_major_ticks()[0].tick2line.get_visible()
        assert not ax.yaxis.get_major_ticks()[0].tick2line.get_visible()
        label = arc.add_panel_label(ax, "B")
        assert label.get_text() == "B"
        assert label.get_fontweight() == "bold" and label.get_ha() == "left" and label.xy == (0, 1)
    assert mpl.rcParams == previous


@pytest.mark.parametrize("installed", ["Liberation Sans", "Arimo", None])
def test_font_fallback_prefers_arial_metric_fonts(monkeypatch, installed):
    searched = []

    def findfont(family, *, fallback_to_default):
        assert not fallback_to_default
        searched.append(family)
        if family != installed:
            raise ValueError(family)
        return "test-font.ttf"

    monkeypatch.setattr(arc.font_manager, "findfont", findfont)
    families = ["Arial", "Helvetica", "Liberation Sans", "Arimo"]
    if installed:
        assert arc._sans_serif() == installed
        assert searched == families[:families.index(installed) + 1]
    else:
        with pytest.warns(RuntimeWarning, match="Arimo.*DejaVu Sans"):
            assert arc._sans_serif() == "DejaVu Sans"
        assert searched == families


def test_schematic_and_data_export_pdf_eps_tsv_and_pdf_render(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    stem = tmp_path / "nested" / "fig.1"
    report = figure_package(stem)
    assert report["panel_completeness"] == report["tsv_structure"] == "passed"
    assert report["pdf_structure"] == "passed (all page fonts embedded; no Type 3 fonts)"
    assert report["eps_structure"] == "passed (Type 42 font headers)"
    assert report["mark_to_record_status"] == report["mark_to_record"]["status"] == "unverified"
    assert "Supply FigureBindings" in report["mark_to_record"]["warning"]
    assert report["eps_visual_check"].startswith(("passed", "untested"))
    assert {p.name for p in stem.parent.iterdir()} == {f"fig.1.{ext}" for ext in ("pdf", "eps", "tsv", "png")}
    with (stem.parent / "fig.1.tsv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        assert reader.fieldnames == "panel series record item quantity value unit note".split()
        saved = list(reader)
    assert saved[0] == schematic()
    assert [r["value"] for r in saved] == ["NA", "0.78", "40", "0.690", "0.87", "0.5", "NA"]
    with pymupdf.open(stem.parent / "fig.1.pdf") as doc:
        page = doc[0]
        assert {"Input", "Score", "Method", "A", "B"} <= set(page.get_text().split())
        pixmap = page.get_pixmap(dpi=120, alpha=False)
        png = pymupdf.Pixmap(stem.parent / "fig.1.png")
        assert pixmap.samples == png.samples  # preview comes from the PDF, not a second Matplotlib render


@pytest.mark.parametrize("option", [{"facecolor": "none", "edgecolor": "red"},
                                    {"facecolor": "red", "edgecolor": "none"}])
def test_unpainted_fill_or_stroke_exports(tmp_path, option):
    fig = plt.figure(figsize=(1, 1))
    fig.add_artist(Rectangle((0.2, 0.2), 0.6, 0.6, **option))
    stem = tmp_path / "opaque"
    with pytest.warns(RuntimeWarning, match="unverified"):
        result = export.export_figure(fig, stem, [schematic()], ("A",), render_png=False)
    assert result["eps_visual_check"].startswith(("passed", "untested"))
    assert not stem.with_suffix(".png").exists()
    eps = stem.with_suffix(".eps").read_text(encoding="utf-8")
    red_paint = eps.split("1 0 0 setrgbcolor", 1)[1].split("grestore", 1)[0].splitlines()
    assert [line.strip() for line in red_paint if line.strip() in ("fill", "stroke")] == [
        "fill" if option["edgecolor"] == "none" else "stroke"
    ]


def test_zero_artist_alpha_overrides_line_color_alpha(tmp_path):
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1], color=(1, 0, 0, 0.4), alpha=0)
    stem = tmp_path / "unpainted"
    with pytest.warns(RuntimeWarning, match="unverified"):
        report = export.export_figure(fig, stem, [schematic()], ("A",), render_png=False)
    assert report["eps_structure"].startswith("passed")
    assert "1 0 0 setrgbcolor" not in stem.with_suffix(".eps").read_text(encoding="utf-8")


@pytest.mark.parametrize("case", ["line alpha", "line RGBA", "patch RGBA", "scatter RGBA",
                                  "mapped scatter RGBA", "text RGBA", "transparent text with bbox",
                                  "annotation arrow", "transparent annotation with arrow",
                                  "image RGBA", "image RGBA with zero artist alpha", "image alpha array"])
def test_rejects_partial_alpha_before_writing(tmp_path, case):
    fig, ax = plt.subplots()
    red = (1, 0, 0, 0.4)
    if case == "line alpha":
        line, = ax.plot([0, 1], [0, 1])
        line.set_alpha(0.5)
    elif case == "line RGBA":
        ax.plot([0, 1], [0, 1], color=red)
    elif case == "patch RGBA":
        ax.add_patch(Rectangle((0.2, 0.2), 0.6, 0.6, facecolor=red, edgecolor="none"))
    elif case == "scatter RGBA":
        ax.scatter([0, 1], [0, 1], c=[red, (0, 0, 1, 1)])
    elif case == "mapped scatter RGBA":
        ax.scatter([0, 1], [0, 1], c=[0, 1], cmap=ListedColormap([red, "blue"]))
    elif case == "text RGBA":
        ax.text(0.2, 0.2, "hello", color=red)
    elif case == "transparent text with bbox":
        ax.text(0.2, 0.2, "hello", alpha=0, bbox={"facecolor": red})
    elif case == "annotation arrow":
        ax.annotate("hello", (0.2, 0.2), (0.4, 0.4), arrowprops={"color": red})
    elif case == "transparent annotation with arrow":
        ax.annotate("hello", (0.2, 0.2), (0.4, 0.4), alpha=0, arrowprops={"color": red})
    elif case == "image RGBA":
        ax.imshow([[red, (0, 0, 1, 1)]])
    elif case == "image RGBA with zero artist alpha":
        ax.imshow([[red, (0, 0, 1, 1)]], alpha=0)
    elif case == "image alpha array":
        ax.imshow([[0, 1]], alpha=[[0.5, 1]])
    remedy = r"flatten raster alpha" if case.startswith("image") else r"tint\(\)"
    with pytest.raises(ValueError, match=rf"Partial transparency.*{remedy}"):
        export.export_figure(fig, tmp_path / "partial", [schematic()], ("A",), render_png=False)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("modify", "message"), [
    (lambda rows: rows[1].pop("note"), "expected exactly"),
    (lambda rows: rows[1].update(record="average"), "unknown record"),
    (lambda rows: rows[1].update(quantity="avg"), "unknown quantity"),
    (lambda rows: rows.pop(0), "missing declared panel.*A"),
    (lambda rows: rows[1].update(value="around 0.8"), "expected a numeric value"),
    (lambda rows: rows[1].update(value="NaN"), "expected a numeric value"),
    (lambda rows: rows[1].update(value="NA", note="unavailable"), "NA requires note=missing"),
    (lambda rows: rows[0].update(note=""), "schematic requires"),
    (lambda rows: rows[2].update(series="other method"), "missing companion quantity=n"),
])
def test_tsv_errors_do_not_publish_partial_bundle(tmp_path, modify, message):
    fig = plt.figure()
    rows = data_rows()
    modify(rows)
    with pytest.raises(ValueError, match=message):
        export.export_figure(fig, tmp_path / "bad", rows, ("A", "B"), render_png=False)
    assert not list(tmp_path.iterdir())


def test_failed_reexport_leaves_existing_bundle_unchanged(tmp_path):
    stem = tmp_path / "previous"
    figure_package(stem, preview=False)
    old = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    broken = data_rows()[1:]
    with pytest.raises(ValueError, match="missing declared panel"):
        export.export_figure(plt.figure(), stem, broken, ("A", "B"), render_png=False)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == old


def validate_cli(script, stem, *args, env=None):
    return subprocess.run([sys.executable, str(script), "--validate", str(stem), *args],
                          cwd=stem.parent, capture_output=True, text=True, check=False, env=env)


def test_tsv_literal_double_quotes_round_trip_through_cli(tmp_path):
    stem = tmp_path / "quoted"
    rows = [row(panel='"A"', series='method "A"', record="interval", item='5" ruler',
                quantity="ci_low", value="0.690", unit="µm", note='95% CI (bootstrap "BCa")')]
    fig, ax = plt.subplots()
    ax.plot([0], [0.69], "o")
    with pytest.warns(RuntimeWarning, match="unverified"):
        report = export.export_figure(fig, stem, rows, ('"A"',), render_png=False)
    assert report["tsv_structure"] == "passed"
    assert stem.with_suffix(".tsv").read_bytes() == (
        'panel\tseries\trecord\titem\tquantity\tvalue\tunit\tnote\n'
        '"A"\tmethod "A"\tinterval\t5" ruler\tci_low\t0.690\tµm\t95% CI (bootstrap "BCa")\n'
    ).encode("utf-8")
    valid = validate_cli(SCRIPTS / "export_figure.py", stem, "--panels", '"A"')
    assert valid.returncode == 0, valid.stderr
    assert "panel_completeness: 'passed'" in valid.stdout
    assert "tsv_structure: 'passed'" in valid.stdout


def test_standalone_cli_checks_declared_panels_and_exact_header(tmp_path):
    # Installed copies run without a repository checkout or any other skill.
    local = tmp_path / "copied-skill"
    shutil.copytree(SKILL, local)
    cli = local / "scripts" / "export_figure.py"
    stem = tmp_path / "composite"
    figure_package(stem, preview=False)
    valid = validate_cli(cli, stem, "--panels", "A,B")
    assert valid.returncode == 0, valid.stderr
    assert "panel_completeness: 'passed'" in valid.stdout
    tsv = stem.with_suffix(".tsv")
    all_rows = tsv.read_text(encoding="utf-8").splitlines(keepends=True)
    tsv.write_text("".join(line for line in all_rows if not line.startswith("A\t")), encoding="utf-8")
    incomplete = validate_cli(cli, stem, "--panels", "A,B")
    assert incomplete.returncode != 0 and "missing declared panel(s): A" in incomplete.stderr
    unverified = validate_cli(cli, stem)
    assert unverified.returncode == 0, unverified.stderr
    assert "panel_completeness: 'unverified (no --panels supplied)'" in unverified.stdout
    tsv.write_text("\t".join(tsv.read_text(encoding="utf-8").split("\t")[1:]), encoding="utf-8")
    wrong_header = validate_cli(cli, stem, "--panels", "A,B")
    assert wrong_header.returncode != 0 and "TSV header" in wrong_header.stderr


@pytest.mark.parametrize(("rc", "message"), [
    ({"pdf.use14corefonts": True, "font.family": "Helvetica"}, "not embedded"),
    ({"pdf.fonttype": 3}, "Type 3 font"),
])
def test_pdf_check_scans_every_page_and_rejects_bad_fonts(tmp_path, rc, message):
    pymupdf = pytest.importorskip("pymupdf")
    stem = tmp_path / "font"
    figure_package(stem, preview=False)
    first = stem.with_suffix(".pdf")
    second = tmp_path / "bad-font.pdf"
    with mpl.rc_context(rc):
        fig = plt.figure()
        fig.text(0.2, 0.5, "Other page")
        fig.savefig(second)
    # Matplotlib's PdfPages shares one fonts dictionary across pages. Merge
    # separately generated PDFs to ensure only page 2 declares a bad font.
    with pymupdf.open() as combined, pymupdf.open(first) as clean, pymupdf.open(second) as bad:
        combined.insert_pdf(clean)
        combined.insert_pdf(bad)
        combined.save(tmp_path / "combined.pdf")
    (tmp_path / "combined.pdf").replace(first)
    with pytest.raises(ValueError, match=rf"page 2.*{message}"):
        export.validate_package(stem, ("A", "B"))


@pytest.mark.parametrize(("old", "new", "message"), [
    (b"EPSF-3.0", b"PDF-3.0", "EPSF header"),
    (b"%%BoundingBox:", b"%%BoundingBoxTypo:", "numeric %%BoundingBox"),
    (b"%%EOF", b"%%truncated", "final %%EOF"),
    (b"/FontType 42 def", b"/FontType 3 def", "Type 42"),
])
def test_eps_structure_rejects_bad_headers(tmp_path, old, new, message):
    stem = tmp_path / "eps"
    figure_package(stem, preview=False)
    eps = stem.with_suffix(".eps")
    data = eps.read_bytes()
    assert old in data
    eps.write_bytes(data.replace(old, new))
    with pytest.raises(ValueError, match=message):
        export.validate_package(stem, ("A", "B"))


def test_no_pymupdf_means_unverified_pdf_not_an_agg_preview(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "pymupdf", None)
    stem = tmp_path / "optional"
    report = figure_package(stem, preview=False)
    assert report["pdf_structure"].startswith("unverified (PyMuPDF unavailable")
    with pytest.raises(ValueError, match="PyMuPDF is needed for the PDF preview"):
        figure_package(stem, preview=True)
    assert not stem.with_suffix(".png").exists()


@pytest.mark.parametrize("make_axes", [False, True])
def test_blank_figure_with_numeric_tsv_is_rejected(tmp_path, make_axes):
    if make_axes:
        fig, ax = plt.subplots()
        ax.grid()
        ax.plot([], [])
        ax.scatter([], [])
        ax.plot([0, 1], [2, 3], visible=False)
        ax.text(0.5, 0.5, "  ")
        ax.text(0.5, 0.5, "invisible", visible=False)
        ax.text(0.5, 0.5, "unpainted", alpha=0)
    else:
        fig = plt.figure()
    with pytest.raises(ValueError, match="Blank figure.*numeric TSV.*visible data-bearing artist"):
        export.export_figure(fig, tmp_path / "blank", data_rows(), ("A", "B"), render_png=False)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("modify", "message"), [
    (lambda rows: rows[2].update(value=-1), "n requires a positive integer"),
    (lambda rows: rows[2].update(value=0), "n requires a positive integer"),
    (lambda rows: rows[2].update(value=1.5), "n requires a positive integer"),
    (lambda rows: rows[2].update(value="NA", note="missing"), "n requires a positive integer"),
    (lambda rows: rows.append(row(record="stat", quantity="p_value", value=1.75)), "p_value must be between"),
    (lambda rows: rows.append(row(record="stat", quantity="p_value", value=-0.1)), "p_value must be between"),
    (lambda rows: rows[3].update(value=0.9), "ci_low must be <= ci_high"),
    (lambda rows: (rows[3].update(quantity="iqr_low", value=1), rows[4].update(quantity="iqr_high")),
     "iqr_low must be <= iqr_high"),
    (lambda rows: rows.append(dict(rows[1], value=4.5)), "conflicting duplicate row"),
])
def test_tsv_domain_errors(tmp_path, modify, message):
    rows = data_rows()
    modify(rows)
    with pytest.raises(ValueError, match=message):
        export.export_figure(plt.figure(), tmp_path / "invalid", rows, ("A", "B"), render_png=False)
    assert not list(tmp_path.iterdir())


def test_numeric_text_table_is_not_blank_but_remains_unverified(tmp_path):
    fig, ax = plt.subplots()
    ax.axis("off")
    ax.text(0.5, 0.5, "0.91")
    rows = [row(record="cell", quantity="cell", value=0.91)]
    stem = tmp_path / "text-table"
    with pytest.warns(RuntimeWarning, match="Mark-to-record coverage unverified"):
        report = export.export_figure(fig, stem, rows, "B", render_png=False)["mark_to_record"]
    assert report["status"] == "unverified" and report["expected"] == 1
    assert report["unbound_artists"] == 0
    assert stem.with_suffix(".pdf").is_file()


def two_observations():
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings = export.FigureBindings()
    items = ("slow-1", "slow-2")
    points = ax.scatter([0, 1], [2, 3])
    bindings.bind(points, panel="B", series="Slow", items=items, quantity="y")
    mean_line = ax.hlines(2.5, -0.25, 1.25, color="black")
    bindings.bind(mean_line, panel="B", series="Slow", items="average", quantity="mean",
                  record="summary", axis="segments_y")
    rows = [row(series="Slow", record="observation", item=item, quantity="y", value=value)
            for item, value in zip(items, (2, 3))]
    rows += [row(series="Slow", item="average", value=2.5),
             row(series="Slow", record="stat", item="average", quantity="n", value="2.0")]
    return fig, ax, bindings, rows


@pytest.mark.parametrize("strict", [False, True])
def test_seeded_mean_mutation_rejected_in_either_mode(tmp_path, strict):
    fig, _, bindings, rows = two_observations()
    rows[2]["value"] = 4.5
    with pytest.raises(ValueError, match=r"Mark-to-record mismatch: .*average.*expected 4\.5.*2\.5"):
        export.export_figure(fig, tmp_path / "wrong-mean", rows, "B", bindings=bindings, strict=strict)
    assert not list(tmp_path.iterdir())


def test_seeded_observation_swap_rejected_after_plotting(tmp_path):
    fig, ax, bindings, rows = two_observations()
    ax.collections[0].set_offsets([[0, 3], [1, 2]])
    with pytest.raises(ValueError, match="Mark-to-record mismatch: .*slow-1.*slow-2"):
        export.export_figure(fig, tmp_path / "swapped-items", rows, "B", bindings=bindings)


@pytest.mark.parametrize("strict", [False, True])
def test_partial_coverage_counts_all_source_rows_and_artists(tmp_path, strict):
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings, rows = export.FigureBindings(), []
    for value in range(20):
        item = f"trial-{value}"
        point, = ax.plot([value], [value], "o")
        if value != 19:
            bindings.bind(point, panel="B", series="method", items=item, quantity="y")
        rows.append(row(record="observation", item=item, quantity="y", value=value))
    rows.append(row(record="stat", quantity="n", value=20))
    bindings.bind_count(panel="B", series="method", item="dataset", quantity="y")
    args = fig, tmp_path / "partial", rows, "B"
    if strict:
        with pytest.raises(ValueError, match="coverage incomplete: 19/20 checked"):
            export.export_figure(*args, bindings=bindings, strict=True, render_png=False)
    else:
        with pytest.warns(RuntimeWarning, match="coverage incomplete: 19/20 checked"):
            result = export.export_figure(*args, bindings=bindings, render_png=False)["mark_to_record"]
        assert result["status"] == "incomplete"
        assert result["bound"] == result["checked"] == 19
        assert result["expected"] == 20
        assert result["unbound_records"] == result["unbound_artists"] == 1
        assert result["unbound_record_keys"] == [("B", "method", "observation", "trial-19", "y")]
        assert result["counts_checked"] == 0 and result["counts_expected"] == 1


def test_extra_mark_requires_binding_or_explicit_decoration(tmp_path):
    fig, ax, bindings, rows = two_observations()
    extra = ax.axvline(0.5, label="guide needs designation")
    stem = tmp_path / "extra"
    with pytest.warns(RuntimeWarning, match="1 unbound artists"):
        cover = export.export_figure(fig, stem, rows, "B", bindings=bindings, render_png=False)["mark_to_record"]
    assert cover["status"] == "incomplete" and cover["unbound_records"] == 0
    assert "guide needs designation" in cover["unbound_artist_labels"][0]
    with pytest.raises(ValueError, match="coverage incomplete: .*1 unbound artists"):
        export.export_figure(fig, stem, rows, "B", bindings=bindings, strict=True)
    bindings.mark_decorative(extra)
    ax.axhline(0, gid="convey:decor")
    cover = export.export_figure(fig, stem, rows, "B", bindings=bindings, strict=True,
                                 render_png=False)["mark_to_record"]
    assert cover["status"] == "passed" and cover["unbound_artists"] == 0


def test_input_and_equivalent_duplicate_rows_do_not_add_display_obligations(tmp_path):
    fig, _, bindings, rows = two_observations()
    bindings.bind_count(panel="B", series="Slow", item="average", quantity="y")
    rows.extend([row(series="Slow", record="input", item="slow-1", quantity="y", value=100),
                 dict(rows[0], value="2.0"), dict(rows[3], value=2)])
    report = export.export_figure(fig, tmp_path / "input", rows, "B", bindings=bindings,
                                  strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["expected"] == report["checked"] == 3
    assert report["counts_expected"] == report["counts_checked"] == 1


def test_count_includes_99_undrawn_input_items_and_one_bound_observation(tmp_path):
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings = export.FigureBindings()
    point = ax.scatter([0], [0.42])
    bindings.bind(point, panel="B", series="method", items="item-0", quantity="y")
    bindings.bind_count(panel="B", series="method", item="dataset", quantity="y")
    rows = [row(record="observation", item="item-0", quantity="y", value=0.42),
            row(record="stat", quantity="n", value=100)]
    rows.extend(row(record="input", item=f"item-{i}", quantity="y", value=i) for i in range(1, 100))
    report = export.export_figure(fig, tmp_path / "input-sample", rows, "B", bindings=bindings,
                                  strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["checked"] == report["expected"] == 1
    assert report["counts_checked"] == report["counts_expected"] == 1


def test_na_input_is_not_a_sample_for_summary_count(tmp_path):
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings = export.FigureBindings()
    summary, = ax.plot([0], [5], "o")
    bindings.bind(summary, panel="B", series="method", items="dataset", quantity="mean", record="summary")
    bindings.bind_count(panel="B", series="method", item="dataset", quantity="y")
    rows = [row(value=5), row(record="stat", quantity="n", value=1),
            row(record="input", item="a", quantity="y", value=5),
            row(record="input", item="b", quantity="y", value="NA", note="missing")]
    report = export.export_figure(fig, tmp_path / "missing-input", rows, "B", bindings=bindings,
                                  strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["expected"] == 1
    assert report["counts_expected"] == report["counts_checked"] == 1


def test_summary_without_observation_or_input_items_has_no_automatic_count_check(tmp_path):
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings = export.FigureBindings()
    summary, = ax.plot([0], [0.78], "o")
    bindings.bind(summary, panel="B", series="method", items="dataset", quantity="mean", record="summary")
    rows = [row(), row(record="stat", quantity="n", value=100)]
    args = fig, tmp_path / "summary-only", rows, "B"
    report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["counts_checked"] == report["counts_expected"] == 0
    bindings.bind_count(panel="B", series="method", item="dataset")
    with pytest.raises(ValueError, match="expected n=100, found 0 distinct observation/input IDs"):
        export.export_figure(*args, bindings=bindings, strict=True, render_png=False)


def test_observation_id_count_is_only_verified_when_requested(tmp_path):
    fig, _, bindings, rows = two_observations()
    rows[-1]["value"] = 3
    args = fig, tmp_path / "unbound-n", rows, "B"
    report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["counts_expected"] == report["counts_checked"] == 0
    bindings.bind_count(panel="B", series="Slow", item="average")
    with pytest.raises(ValueError, match="expected n=3, found 2 distinct observation/input IDs"):
        export.export_figure(*args, bindings=bindings, strict=True, render_png=False)


def test_technical_replicates_can_have_a_smaller_independent_sample_count(tmp_path):
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings = export.FigureBindings()
    items = [f"mouse-{mouse}-tile-{tile}" for mouse in range(1, 4) for tile in (1, 2)]
    point_values = [2, 3, 3, 4, 4, 5]
    points = ax.scatter(range(6), point_values)
    bindings.bind(points, panel="B", series="method", items=items, quantity="y")
    rows = [row(record="observation", item=item, quantity="y", value=value)
            for item, value in zip(items, point_values)]
    rows.append(row(record="stat", quantity="n", value=3, unit="mice"))
    args = fig, tmp_path / "technical-replicates", rows, "B"
    report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["checked"] == 6 and report["counts_checked"] == 0
    bindings.bind_count(panel="B", series="method", item="dataset", expected_n=3)
    report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["counts_expected"] == report["counts_checked"] == 1
    rows[-1]["value"] = 6
    with pytest.raises(ValueError, match="TSV n=6 does not match declared expected_n=3"):
        export.export_figure(*args, bindings=bindings, strict=True, render_png=False)


def test_quantity_specific_count_excludes_missing_inputs_for_that_quantity(tmp_path):
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings = export.FigureBindings()
    summary, = ax.plot([0], [3], "o")
    bindings.bind(summary, panel="B", series="method", items="dataset", quantity="mean", record="summary")
    rows = [row(value=3), row(record="stat", quantity="n", value=2)]
    for item, x, y in (("a", 1, 2), ("b", 2, 4), ("c", 3, "NA")):
        rows.extend([row(record="input", item=item, quantity="x", value=x),
                     row(record="input", item=item, quantity="y", value=y, note="missing" if y == "NA" else "")])
    args = fig, tmp_path / "multivariable", rows, "B"
    report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["counts_expected"] == report["counts_checked"] == 0
    bindings.bind_count(panel="B", series="method", item="dataset", quantity="y")
    report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["counts_expected"] == report["counts_checked"] == 1


def test_schematic_axes_tag_and_strict_unverified(tmp_path):
    fig, (a, _) = plt.subplots(1, 2, figsize=(2, 1))
    a.set_gid("convey:panel:A")
    a.add_patch(FancyBboxPatch((0.2, 0.2), 0.6, 0.6))
    args = fig, tmp_path / "schematic", [schematic()], "A"
    with pytest.raises(ValueError, match="coverage unverified"):
        export.export_figure(*args, strict=True)
    report = export.export_figure(*args, bindings=export.FigureBindings(), strict=True,
                                  render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["expected"] == report["unbound_artists"] == 0


def test_artist_encodings_supported_with_transform_and_pixel_values(tmp_path):
    fig, axes = plt.subplots(2, 3, figsize=(4, 3))
    rows, bindings = [], export.FigureBindings()

    def bind(artist, axis, source, *, transform=None):
        series = axis
        items = [f"cell-{i}" for i in range(len(source))]
        for item, value in zip(items, source):
            rows.append(row(series=series, record="observation", item=item, quantity="y", value=value))
        bindings.bind(artist, panel="B", series=series, items=items, quantity="y", axis=axis,
                      transform=transform)

    bind(axes[0, 0].bar([0, 1], [1, 2]), "height", [0.1, 0.01], transform=lambda p: -math.log10(p))
    bind(list(axes[0, 1].barh([0, 1], [3, 4])), "width", [3, 4])
    bind(axes[0, 2].plot([0, 1], [2, 3])[0], "y", [2, 3])
    bind(axes[1, 0].vlines([0, 1], 0, 1), "segments_x", [0, 1])
    bind(axes[1, 1].imshow([[2, 3], [4, 5]]), "value", [2, 3, 4, 5])
    vertical = axes[1, 2].axvline(0.4)
    rows.append(row(series="x", record="reference", item="threshold", quantity="reference", value=.4))
    bindings.bind(vertical, panel="B", series="x", items="threshold", quantity="reference",
                  axis="x", record="reference")
    report = export.export_figure(fig, tmp_path / "encodings", rows, "B", bindings=bindings,
                                  strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["checked"] == 13


def test_unsupported_encoding_cannot_be_certified(tmp_path):
    fig, ax = plt.subplots(figsize=(2, 2))
    patch = ax.add_patch(FancyBboxPatch((.2, .2), .6, .6))
    bindings = export.FigureBindings()
    bindings.bind(patch, panel="B", series="method", items="point", quantity="y")
    args = fig, tmp_path / "unsupported", [row(record="observation", item="point", quantity="y")], "B"
    with pytest.warns(RuntimeWarning, match="1 unsupported bindings"):
        report = export.export_figure(*args, bindings=bindings, render_png=False)["mark_to_record"]
    assert report["status"] == "incomplete" and report["unsupported"] == 1
    assert "FancyBboxPatch" in report["unsupported_bindings"][0]
    with pytest.raises(ValueError, match="1 unsupported bindings"):
        export.export_figure(*args, bindings=bindings, strict=True, render_png=False)


@pytest.mark.parametrize("strict", [False, True])
def test_numeric_scatter_outside_axes_view_is_rejected(tmp_path, strict):
    fig, ax = plt.subplots()
    ax.set(xlim=(-1, 1), ylim=(0, 1))
    point = ax.scatter([0], [2])
    bindings = export.FigureBindings()
    bindings.bind(point, panel="B", series="method", items="hidden", quantity="y")
    rows = [row(record="observation", item="hidden", quantity="y", value=2)]
    with pytest.raises(ValueError, match="Mark-to-record mismatch: .*hidden.*clipped outside the axes view"):
        export.export_figure(fig, tmp_path / "hidden", rows, "B", bindings=bindings, strict=strict)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("kind", ["scatter", "line marker"])
def test_marker_center_outside_view_passes_when_marker_overlaps_axes(tmp_path, kind):
    fig, ax = plt.subplots(figsize=(4, 3), dpi=125, layout="constrained")
    ax.set(xlim=(0, 1), ylim=(0, 1))
    if kind == "scatter":
        artist = ax.scatter([1.01], [0.5], s=400)
    else:
        artist, = ax.plot([1.01], [0.5], "o", markersize=20)
    bindings = export.FigureBindings()
    bindings.bind(artist, panel="B", series="method", items="overlaps", quantity="y")
    rows = [row(record="observation", item="overlaps", quantity="y", value=0.5)]
    report = export.export_figure(fig, tmp_path / "overlaps", rows, "B", bindings=bindings,
                                  strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["checked"] == 1


def test_ndarray_marker_on_a_marker_only_line_exports(tmp_path):
    fig, ax = plt.subplots(figsize=(2, 2))
    line, = ax.plot([0, 1], [0, 1], linestyle="none", marker=np.array([[0, 0], [1, 0], [.5, 1]]))
    bindings = export.FigureBindings()
    bindings.bind(line, panel="B", series="method", items=("first", "second"), quantity="y")
    rows = [row(record="observation", item=item, quantity="y", value=value)
            for item, value in [("first", 0), ("second", 1)]]
    report = export.export_figure(fig, tmp_path / "custom-marker", rows, "B", bindings=bindings,
                                  strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["checked"] == 2


@pytest.mark.parametrize("kind", ["scatter", "line marker"])
@pytest.mark.parametrize("dpi", [72, 144])
@pytest.mark.parametrize("outside_pt", [13, 15])
def test_diamond_clipping_uses_its_drawn_path_extent(tmp_path, kind, dpi, outside_pt):
    fig, ax = plt.subplots(figsize=(4, 3), dpi=dpi)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    fig.canvas.draw()
    x, _ = ax.transData.inverted().transform((ax.bbox.xmax + outside_pt * dpi / 72, ax.bbox.ymin))
    if kind == "scatter":
        artist = ax.scatter([x], [0.5], s=400, marker="D", linewidths=0)
    else:
        artist, = ax.plot([x], [0.5], linestyle="none", marker="D", markersize=20, markeredgewidth=0)
    bindings = export.FigureBindings()
    bindings.bind(artist, panel="B", series="method", items="diamond", quantity="y")
    rows = [row(record="observation", item="diamond", quantity="y", value=0.5)]
    args = fig, tmp_path / "diamond", rows, "B"
    # The actual half-width is sqrt(200) pt (~14.14): 13 pt overlaps, 15 pt does not.
    if outside_pt == 15:
        with pytest.raises(ValueError, match="diamond.*clipped outside the axes view"):
            export.export_figure(*args, bindings=bindings, strict=True, render_png=False)
    else:
        report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
        assert report["status"] == "passed" and report["checked"] == 1


@pytest.mark.parametrize("kind", ["scatter", "line marker"])
def test_diamond_bounds_overlap_corner_but_marker_does_not(tmp_path, kind):
    fig, ax = plt.subplots(figsize=(4, 3), dpi=72)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    fig.canvas.draw()
    # Its bounds reach the view in both directions, but the nearest corner is
    # 20 px away along diamond coordinates, beyond the 14.14 px diagonal radius.
    x, y = ax.transData.inverted().transform((ax.bbox.xmax + 10, ax.bbox.ymax + 10))
    if kind == "scatter":
        artist = ax.scatter([x], [y], s=400, marker="D", linewidths=0)
    else:
        artist, = ax.plot([x], [y], linestyle="none", marker="D", markersize=20, markeredgewidth=0)
    bindings = export.FigureBindings()
    bindings.bind(artist, panel="B", series="method", items="corner-diamond", quantity="y")
    rows = [row(record="observation", item="corner-diamond", quantity="y", value=y)]
    with pytest.raises(ValueError, match="corner-diamond.*clipped outside the axes view"):
        export.export_figure(fig, tmp_path / "corner-diamond", rows, "B", bindings=bindings,
                             strict=True, render_png=False)


@pytest.mark.parametrize("kind", ["scatter", "line marker"])
@pytest.mark.parametrize("edgecolor", ["black", "none"])
def test_marker_edge_only_overlap_keeps_the_mark_visible(tmp_path, kind, edgecolor):
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    fig.canvas.draw()
    # The marker center is five points beyond the right axes edge. Its fill
    # is much smaller, so only an opaque 20-pt marker stroke reaches the view.
    x, _ = ax.transData.inverted().transform((ax.bbox.xmax + 5 * fig.dpi / 72, ax.bbox.ymin))
    if kind == "scatter":
        artist = ax.scatter([x], [0.5], s=1, linewidths=20, edgecolors=edgecolor)
    else:
        artist, = ax.plot([x], [0.5], "o", markersize=1, markeredgewidth=20, markeredgecolor=edgecolor)
    bindings = export.FigureBindings()
    bindings.bind(artist, panel="B", series="method", items="edge-point", quantity="y")
    rows = [row(record="observation", item="edge-point", quantity="y", value=0.5)]
    # The PDF and PS backends can rasterize this extreme stroke differently.
    # Check staged-record fidelity independently of the EPS visual comparison.
    tsv = tmp_path / "edge-overlap.tsv"
    export._write_tsv(tsv, rows)
    report = export._mark_coverage(export._validate_tsv(tsv, {"B"}), fig=fig, bindings=bindings)
    if edgecolor == "none":
        with pytest.raises(ValueError, match="edge-point.*clipped outside the axes view"):
            export._enforce_mark_coverage(report, strict=True)
    else:
        export._enforce_mark_coverage(report, strict=True)
        assert report["status"] == "passed" and report["checked"] == 1


def test_scatter_clipping_uses_each_points_own_size(tmp_path):
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    artist = ax.scatter([1.02, 1.02], [0.25, 0.75], s=[400, 1])
    bindings = export.FigureBindings()
    bindings.bind(artist, panel="B", series="method", items=["large", "small"], quantity="y")
    rows = [row(record="observation", item=item, quantity="y", value=value)
            for item, value in [("large", 0.25), ("small", 0.75)]]
    with pytest.raises(ValueError, match="small.*clipped outside the axes view") as error:
        export.export_figure(fig, tmp_path / "mixed-sizes", rows, "B", bindings=bindings, strict=True)
    assert "large" not in str(error.value)


def test_intersecting_segments_and_bars_in_inverted_axes_are_visible(tmp_path):
    fig, ax = plt.subplots(figsize=(2, 2))
    ax.set(xlim=(101, 100), ylim=(101, 100))
    bindings = export.FigureBindings()
    artists = [ax.hlines(100.5, 99, 102), ax.vlines(100.5, 99, 102), ax.axhline(100.25),
               ax.bar([100.6], [3], bottom=99, width=.1), ax.scatter([101], [100.4]),
               ax.scatter([100.4], [100 - .005], clip_on=False)]
    rows = []
    for i, (artist, axis, value) in enumerate(zip(artists, ("segments_y", "segments_x", "y", "height", "y", "y"),
                                                  (100.5, 100.5, 100.25, 3, 100.4, 100 - .005))):
        item = str(i)
        bindings.bind(artist, panel="B", series="method", items=item, quantity="y", axis=axis)
        rows.append(row(record="observation", item=item, quantity="y", value=value))
    report = export.export_figure(fig, tmp_path / "intersects", rows, "B", bindings=bindings,
                                  strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["checked"] == len(artists)


@pytest.mark.parametrize("kind", ["segments", "bar", "line", "line with gap", "marker-only line", "image"])
def test_clipped_segment_bar_line_or_image_cell_cannot_be_certified(tmp_path, kind):
    fig, ax = plt.subplots()
    if kind == "segments":
        artist, axis, value = ax.hlines(0.5, 2, 3), "segments_y", 0.5
    elif kind == "bar":
        artist, axis, value = ax.bar([3], [0.5]), "height", 0.5
    elif kind == "line":
        artist, axis, value = ax.axvline(2), "x", 2
    elif kind == "line with gap":
        artist, = ax.plot([-2, np.nan, 3], [0.5] * 3)
        axis, value = "y", 0.5
    elif kind == "marker-only line":
        artist, = ax.plot([-2, 3], [0.5, 0.5], "o")
        axis, value = "y", 0.5
    else:
        artist, axis, value = ax.imshow([[2]], extent=(2, 3, 2, 3)), "value", 2
    ax.set(xlim=(0, 1), ylim=(0, 1))
    bindings = export.FigureBindings()
    bindings.bind(artist, panel="B", series="method", items="offscreen", quantity="y", axis=axis)
    rows = [row(record="observation", item="offscreen", quantity="y", value=value)]
    with pytest.raises(ValueError, match="offscreen.*clipped outside the axes view"):
        export.export_figure(fig, tmp_path / kind, rows, "B", bindings=bindings, strict=True)


def image_with_missing_cell():
    fig, ax = plt.subplots(figsize=(2, 2))
    image = ax.imshow([[0, np.nan], [1, 2]], cmap=mpl.colormaps["viridis"].with_extremes(bad="white"))
    bindings = export.FigureBindings()
    # Bind in row-major order: the second image element has the source ID c3.
    bindings.bind(image, panel="B", series="method", record="cell", quantity="cell", axis="value",
                  items=("c1", "c3", "c2", "c4"))
    rows = [row(record="cell", item=f"c{i}", quantity="cell", value=value,
                note="missing" if value == "NA" else "") for i, value in enumerate((0, 1, "NA", 2), 1)]
    return fig, bindings, rows


@pytest.mark.parametrize("strict", [False, True])
def test_masked_cell_matches_tsv_missing_row(tmp_path, strict):
    fig, bindings, rows = image_with_missing_cell()
    report = export.export_figure(fig, tmp_path / "missing", rows, "B", bindings=bindings,
                                  strict=strict, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["expected"] == report["checked"] == 3
    assert report["missing_checked"] == 1
    assert report["verified_missing_record_keys"] == [("B", "method", "cell", "c3", "cell")]


@pytest.mark.parametrize("case", ["numeric source", "numeric image"])
def test_mismatch_between_numeric_and_missing_values(tmp_path, case):
    fig, bindings, rows = image_with_missing_cell()
    if case == "numeric source":
        rows[2].update(value=0.5, note="")
        message = r"c3.*expected 0\.5 on value, plotted nan"
    else:
        fig.axes[0].images[0].set_data([[0, 0.5], [1, 2]])
        message = r"c3.*expected NA on value, plotted 0\.5"
    with pytest.raises(ValueError, match=message):
        export.export_figure(fig, tmp_path / "mismatch", rows, "B", bindings=bindings, strict=True)


@pytest.mark.parametrize("artist_kind", ["line", "scatter", "separate missing point"])
def test_missing_line_and_scatter_elements_are_verified(tmp_path, artist_kind):
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings = export.FigureBindings()
    if artist_kind == "separate missing point":
        artists = [ax.scatter([0], [1]), ax.scatter([1], [np.nan])]
        for artist, item in zip(artists, ("present", "missing")):
            bindings.bind(artist, panel="B", series="method", items=item, quantity="y")
    else:
        artist = (ax.scatter([0, 1], [1, np.nan]) if artist_kind == "scatter" else
                  ax.plot([0, 1], [1, np.nan], "o-")[0])
        bindings.bind(artist, panel="B", series="method", items=("present", "missing"), quantity="y")
    rows = [row(record="observation", item="present", quantity="y", value=1),
            row(record="observation", item="missing", quantity="y", value="NA", note="missing")]
    report = export.export_figure(fig, tmp_path / "missing", rows, "B", bindings=bindings,
                                  strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["checked"] == report["missing_checked"] == 1


@pytest.mark.parametrize("kind", ["scatter", "line"])
def test_unbound_all_nan_artist_prevents_strict_coverage(tmp_path, kind):
    fig, ax = plt.subplots(figsize=(2, 2))
    bindings = export.FigureBindings()
    point = ax.scatter([0], [1])
    bindings.bind(point, panel="B", series="method", items="present", quantity="y")
    rows = [row(record="observation", item="present", quantity="y", value=1),
            row(record="observation", item="absent", quantity="y", value="NA", note="missing")]
    args = fig, tmp_path / "nan-artist", rows, "B"
    # A missing TSV row need not have a corresponding artist at all.
    report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["missing_checked"] == 0
    missing_artist = ax.scatter([1], [np.nan]) if kind == "scatter" else ax.plot([1], [np.nan], "o")[0]
    with pytest.raises(ValueError, match="coverage incomplete: .*1 unbound artists"):
        export.export_figure(*args, bindings=bindings, strict=True, render_png=False)
    bindings.mark_decorative(missing_artist)
    report = export.export_figure(*args, bindings=bindings, strict=True, render_png=False)["mark_to_record"]
    assert report["status"] == "passed" and report["unbound_artists"] == 0


@pytest.mark.parametrize("kind", ["AxesImage", "FigureImage", "BboxImage"])
def test_binary_transparent_image_pixels_rejected(tmp_path, kind):
    fig, ax = plt.subplots()
    if kind == "AxesImage":
        ax.imshow([[0, np.nan], [1, 2]], cmap="viridis")
    else:
        rgba = [[[0, 0, 0, 0], [1, 1, 1, 1]]]
        if kind == "FigureImage":
            fig.figimage(rgba)
        else:
            fig.add_artist(BboxImage(Bbox.from_bounds(0, 0, 20, 20))).set_data(rgba)
    with pytest.raises(ValueError, match=rf"{kind}.*flatten raster alpha.*opaque colormap bad color"):
        export.export_figure(fig, tmp_path / "masked", [schematic()], "A", render_png=False)


def test_opaque_missing_pixel_color_and_tight_bbox_export(tmp_path):
    fig, ax = plt.subplots(figsize=(3, 3))
    ax.imshow([[0, np.nan], [1, 2]], cmap=mpl.colormaps["viridis"].with_extremes(bad="white"))
    stem = tmp_path / "flattened"
    with pytest.warns(RuntimeWarning, match="unverified"):
        export.export_figure(fig, stem, [schematic()], "A", bbox_inches="tight")
    pymupdf = pytest.importorskip("pymupdf")
    with pymupdf.open(stem.with_suffix(".pdf")) as pdf:
        assert pdf[0].rect.width != pytest.approx(3 * 72)


def test_rasterizing_opaque_whole_axes_composites_alpha_without_ps_warning(tmp_path, caplog, capfd):
    fig, ax = plt.subplots(figsize=(2, 2))
    ax.imshow([[0, np.nan], [1, 2]], cmap="viridis")
    ax.scatter([0, 1], [0, 1], alpha=.35, color="red")
    ax.set_rasterized(True)
    stem = tmp_path / "rasterized"
    with pytest.warns(RuntimeWarning, match="unverified"):
        report = export.export_figure(fig, stem, [schematic()], "A", render_png=False)
    assert report["rasterized_axes"] == 1
    assert "colorimage" in stem.with_suffix(".eps").read_text(encoding="utf-8")
    assert "transparency" not in caplog.text
    assert capfd.readouterr().err == ""


@pytest.mark.parametrize("kind", ["line", "patch", "collection", "text", "shadow"])
def test_partial_alpha_path_effects_rejected(tmp_path, kind):
    fig, ax = plt.subplots()
    if kind == "line":
        artist, = ax.plot([0, 1], [0, 1])
    elif kind in ("patch", "shadow"):
        artist = ax.add_patch(Rectangle((.1, .1), .4, .4))
    elif kind == "collection":
        artist = ax.scatter([0, 1], [0, 1])
    else:
        artist = ax.text(.5, .5, "halo")
    effect = (patheffects.SimplePatchShadow() if kind == "shadow" else
              patheffects.withStroke(foreground=(1, 1, 1, .5)))
    artist.set_path_effects([effect])
    with pytest.raises(ValueError, match="Partial transparency.*path effect"):
        export.export_figure(fig, tmp_path / "halo", [schematic()], "A", render_png=False)


@pytest.mark.parametrize("whole_axes", [False, True])
def test_rasterization_without_an_opaque_composited_backdrop_is_rejected(tmp_path, whole_axes):
    fig, ax = plt.subplots()
    mark = ax.scatter([0], [1], alpha=.35)
    if whole_axes:
        ax.set_rasterized(True)
        ax.set_axis_off()
    else:
        mark.set_rasterized(True)
    with pytest.raises(ValueError, match="Partial transparency"):
        export.export_figure(fig, tmp_path / "not-flattened", [schematic()], "A", render_png=False)


def test_hatched_patch_is_validated_without_new_matplotlib_api(monkeypatch):
    fig, ax = plt.subplots()
    ax.add_patch(Rectangle((.2, .2), .6, .6, hatch="//"))
    monkeypatch.delattr(Patch, "get_hatchcolor", raising=False)
    assert export._reject_partial_alpha(fig) == 0


def test_transparent_legend_frame_error_mentions_how_to_fix_it(tmp_path):
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1], label="Series")
    ax.legend()
    with pytest.raises(ValueError, match="legend.framealpha=1.*frameon=False"):
        export.export_figure(fig, tmp_path / "legend", [schematic()], "A", render_png=False)


def test_cli_cannot_certify_strict_fidelity_from_files(tmp_path):
    stem = tmp_path / "existing"
    figure_package(stem, preview=False)
    ordinary = validate_cli(SCRIPTS / "export_figure.py", stem)
    assert ordinary.returncode == 0 and "mark_to_record_status: 'unverified'" in ordinary.stdout
    strict = validate_cli(SCRIPTS / "export_figure.py", stem, "--strict")
    assert strict.returncode != 0 and "cannot be certified from files alone" in strict.stderr


def test_eps_visual_comparison_with_fake_ghostscript(tmp_path, monkeypatch):
    pymupdf = pytest.importorskip("pymupdf")
    stem = tmp_path / "visual"
    figure_package(stem, preview=False)
    reference = tmp_path / "eps-render.png"
    with pymupdf.open(stem.with_suffix(".pdf")) as pdf:
        pix = pdf[0].get_pixmap(dpi=150, alpha=False)
    pix.save(reference)
    gs = tmp_path / "gs"
    gs.write_text('''#!/bin/sh
for arg in "$@"; do
    case "$arg" in
        -sOutputFile=*) output=${arg#-sOutputFile=} ;;
        -dSAFER) safe=yes ;;
        -dEPSCrop) crop=yes ;;
        -r150) resolution=yes ;;
    esac
done
[ "$safe:$crop:$resolution" = yes:yes:yes ] || exit 42
/bin/cp "$CONVEY_TEST_EPS_PNG" "$output"
''', encoding="utf-8")
    gs.chmod(0o755)
    monkeypatch.setenv("CONVEY_TEST_EPS_PNG", str(reference))
    monkeypatch.setenv("PATH", str(tmp_path))
    report = export.validate_package(stem, ("A", "B"), require_eps_visual=True)
    assert report["eps_visual_check"].startswith("passed")
    assert report["eps_visual_metrics"] == {"mean_diff": 0, "diff_frac": 0}
    cli = validate_cli(SCRIPTS / "export_figure.py", stem, "--require-eps-visual")
    assert cli.returncode == 0 and "eps_visual_check: 'passed" in cli.stdout

    # A substituted region fails even if a sparse discrepancy is too small
    # to cross the page-wide mean and fraction thresholds.
    pix.set_rect((3, 3, 23, 4), (0, 0, 0))
    pix.save(reference)
    with pytest.raises(ValueError, match="EPS visual mismatch.*local region differs"):
        export._compare_pdf_eps_visual(stem.with_suffix(".pdf"), stem.with_suffix(".eps"), gs_bin=gs)

    pix.set_rect((0, 0, pix.width // 2, pix.height // 2), (0, 0, 0))
    pix.save(reference)
    with pytest.raises(ValueError, match="EPS visual mismatch.*diff_frac"):
        export._compare_pdf_eps_visual(stem.with_suffix(".pdf"), stem.with_suffix(".eps"), gs_bin=gs)


def test_required_eps_visual_check_fails_without_ghostscript(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    stem = tmp_path / "visual"
    report = figure_package(stem, preview=False)
    assert report["eps_visual_check"] == "untested (Ghostscript unavailable)"
    message = r"Ghostscript \(gs\) is required for EPS visual verification"
    with pytest.raises(ValueError, match=message):
        export.validate_package(stem, require_eps_visual=True)
    with pytest.raises(ValueError, match=message):
        export.export_figure(plt.figure(), tmp_path / "required", [schematic()], "A", render_png=False,
                             bindings=export.FigureBindings(), strict=True, require_eps_visual=True)
    assert not (tmp_path / "required.eps").exists()
    cli = validate_cli(SCRIPTS / "export_figure.py", stem, "--require-eps-visual", env=os.environ)
    assert cli.returncode != 0 and re.search(message, cli.stderr)


def test_packaged_figure_rebuild_passes_strict_coverage(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")
    source = ROOT / "examples/figure/make_figure1.py"
    result = runpy.run_path(str(source))["main"](tmp_path / "figure1")
    assert result["layout_check"]["status"] == "passed"
    report = result["mark_to_record"]
    assert report["status"] == "passed"
    assert report["expected"] == report["bound"] == report["checked"] == 20
    assert report["mismatched"] == 0
    assert report["counts_expected"] == report["counts_checked"] == 4
    assert (tmp_path / "figure1.tsv").read_bytes() == source.with_name("figure1.tsv").read_bytes()


def test_nature_palette_and_label_helpers_export_opaque(tmp_path):
    expected = {"accent": "#3B6FA0", "grey": "#B8B8B8", "grey_light": "#D0D0D0",
                "grey_dark": "#767676", "meta_grey": "#888888", "red_perturb": "#D62728",
                "pass_green": "#009E73", "fail_magenta": "#C51B8A", "off_palette_teal": "#2E8B8B"}
    assert arc.NATURE_PALETTE == expected
    assert all(getattr(arc, name.upper()) == color for name, color in expected.items())
    assert arc.ours_vs_grey_palette(0) == (arc.ACCENT, [])
    assert arc.ours_vs_grey_palette(1) == (arc.ACCENT, [arc.GREY])
    assert arc.ours_vs_grey_palette(3) == (arc.ACCENT, [arc.GREY_DARK, "#A3A3A3", arc.GREY_LIGHT])
    custom = arc.ours_vs_grey_palette(3, accent=arc.OFF_PALETTE_TEAL, dark="#303030", light="#A0A0A0")
    assert custom == (arc.OFF_PALETTE_TEAL, ["#303030", "#686868", "#A0A0A0"])
    with arc.apply_nature_style():
        fig, ax = plt.subplots(figsize=(4, 3))
        fig.subplots_adjust(left=0.17, right=0.9, top=0.8, bottom=0.17)
        arc.closed_box(ax)
        ax.set(xticks=[], yticks=[])
        letter = arc.panel_letter(ax, " (B.) ")
        assert (letter.get_text(), letter.get_fontsize(), letter.get_fontweight()) == ("b", 9, "bold")
        identity, metadata = arc.two_tier_label("Semantic color key", "Publication figure style")
        assert (identity, metadata) == ("Semantic color key", "Publication figure style")
        ax.text(.08, .91, identity, transform=ax.transAxes, fontsize=7)
        ax.text(.08, .82, metadata, transform=ax.transAxes, fontsize=6, color=arc.META_GREY)
        for i, (name, color) in enumerate(expected.items()):
            column, line = divmod(i, 5)
            ax.add_patch(Rectangle((.08 + .48 * column, .66 - .13 * line), .07, .08, facecolor=color))
            ax.text(.18 + .48 * column, .70 - .13 * line, name.replace("_", " "), fontsize=6, va="center")
        bindings = export.FigureBindings()
        bindings.mark_schematic_axes(ax)
        report = export.export_figure(fig, tmp_path / "colors", [schematic()], "A", render_png=False,
                                      bindings=bindings, strict=True, strict_layout=True)
    assert report["eps_structure"].startswith("passed")
    assert report["layout_check"]["status"] == "passed"


@pytest.mark.parametrize("direction,location,glyph", [
    ("up", "left", "↑"), ("down", "bottom", "↓"),
    ("left", "top-left", "←"), ("right", "top-right", "→"),
])
def test_goodness_arrow_is_upright_and_in_the_margin(tmp_path, direction, location, glyph):
    with arc.apply_nature_style():
        fig, ax = plt.subplots(figsize=(4, 3))
        fig.subplots_adjust(left=.35, right=.9, top=.82, bottom=.30)
        ax.set(xlabel="Dose (mg)", ylabel="Response (mV)")
        arrow = arc.goodness_arrow(ax, "better", direction=direction, location=location)
        assert arrow.get_text() == f"{glyph} better"
        assert arrow.get_rotation() == 0 and arrow.get_fontsize() == 6
        report = export.export_figure(fig, tmp_path / "cue", [schematic()], "A", render_png=False,
                                      bindings=export.FigureBindings(), strict=True, strict_layout=True)
        r = fig.canvas.get_renderer()
        box = arrow.get_window_extent(r)
        if location == "left":
            assert box.x1 < min(ax.bbox.x0, ax.yaxis.get_tightbbox(r).x0)
        elif location == "bottom":
            assert box.y1 < min(ax.bbox.y0, ax.xaxis.get_tightbbox(r).y0)
        else:
            assert box.y0 > ax.bbox.y1
    assert report["eps_structure"].startswith("passed")
    assert report["layout_check"]["rotated_arrows"] == []


@pytest.mark.parametrize("horizontal", [False, True], ids=["vertical", "horizontal"])
@pytest.mark.parametrize("with_bars", [False, True], ids=["strip", "bar-with-strip"])
def test_group_helpers_export_opaque_bound_observations(tmp_path, horizontal, with_bars):
    values = ((-1, 1), (1, 2, 5), (2, 4))
    categories = ("Zero", "Focal", "Baseline")
    dimension = "x" if horizontal else "y"
    value_index = 0 if horizontal else 1
    with arc.apply_nature_style():
        fig, ax = plt.subplots(figsize=(4, 3))
        if with_bars:
            artists = arc.bar_with_strip(ax, categories, values, ours_index=1, show_median=True,
                                         horizontal=horizontal, seed=42)
            assert set(artists) == {"bars", "strips", "medians", "zero_marks", "colors"}
            assert artists["bars"].errorbar is None
            assert len(artists["zero_marks"]) == 1
            assert tuple(artists["zero_marks"][0].get_offsets()[0]) == (0, 0)
        else:
            artists = arc.strip_with_median(ax, categories, values, ours_index=1,
                                            horizontal=horizontal, seed=42)
            assert set(artists) == {"strips", "medians", "colors"}
            assert len(ax.patches) == 0
        assert artists["colors"] == [arc.GREY_DARK, arc.ACCENT, arc.GREY_LIGHT]
        label_axis = ax.yaxis if horizontal else ax.xaxis
        assert [text.get_text() for text in label_axis.get_ticklabels()] == list(categories)
        bindings, rows = export.FigureBindings(), []
        for i, (name, group) in enumerate(zip(categories, values)):
            strip, median = artists["strips"][i], artists["medians"][i]
            positions = strip.get_offsets()
            np.testing.assert_array_equal(positions[:, value_index], group)
            assert (abs(positions[:, 1 - value_index] - i) <= .14).all()
            assert (strip.get_facecolors()[:, 3] == 1).all() and (strip.get_edgecolors()[:, 3] == 1).all()
            assert len(median.get_segments()) == 1
            np.testing.assert_array_equal(median.get_segments()[0][:, value_index], np.median(group))
            ids = [str(j) for j in range(len(group))]
            rows.extend(row(panel="A", series=name, record="observation", item=item, quantity=dimension,
                            value=value) for item, value in zip(ids, group))
            bindings.bind(strip, panel="A", series=name, items=ids, quantity=dimension, axis=dimension)
            rows.extend([row(panel="A", series=name, quantity="median", value=np.median(group)),
                         row(panel="A", series=name, quantity="n", value=len(group))])
            bindings.bind(median, panel="A", series=name, items="dataset", quantity="median", record="summary",
                          axis=f"segments_{dimension}")
            bindings.bind_count(panel="A", series=name, item="dataset", quantity=dimension)
            if with_bars:
                bar = artists["bars"][i]
                mean_axis = "width" if horizontal else "height"
                assert getattr(bar, f"get_{mean_axis}")() == pytest.approx(np.mean(group))
                assert bar.get_facecolor() == mpl.colors.to_rgba(artists["colors"][i])
                expected_color = "white" if i == 1 else arc.ARC_PALETTE["primary_ink"]
                assert tuple(median.get_colors()[0]) == mpl.colors.to_rgba(expected_color)
                rows.append(row(panel="A", series=name, quantity="mean", value=np.mean(group)))
                if i == 0:
                    bindings.mark_decorative(bar)
                    bar, mean_axis = artists["zero_marks"][0], dimension
                bindings.bind(bar, panel="A", series=name, items="dataset", quantity="mean", record="summary",
                              axis=mean_axis)
        report = export.export_figure(fig, tmp_path / "groups", rows, "A", render_png=False,
                                      bindings=bindings, strict=True, strict_layout=True)
    assert report["eps_structure"].startswith("passed")
    assert report["mark_to_record"]["counts_checked"] == len(categories)


@pytest.mark.parametrize("values,fill,white", [
    ((1, 9, 10), arc.ACCENT, False),  # Median above the mean bar.
    ((-10, -9, -1), arc.ACCENT, False),
    ((-1, 1), arc.ACCENT, False),
    ((0, 0, 1), arc.ACCENT, False),   # Median at the bar's zero edge.
    ((1, 2, 3), arc.ACCENT, False),   # Median at the bar's mean edge.
    ((1, 2, 9), arc.GREY_LIGHT, False),
    ((1, 2, 9), arc.ACCENT, True),
    ((-9, -2, -1), arc.GREY_DARK, True),
])
@pytest.mark.parametrize("horizontal", [False, True])
def test_bar_median_tick_contrasts_with_the_background(values, fill, white, horizontal):
    _, ax = plt.subplots()
    artists = arc.bar_with_strip(ax, ["Focal"], [values], accent=fill, show_median=True, horizontal=horizontal)
    expected = "white" if white else arc.ARC_PALETTE["primary_ink"]
    assert tuple(artists["medians"][0].get_colors()[0]) == mpl.colors.to_rgba(expected)


@pytest.mark.parametrize("inverted", [False, True])
def test_end_of_line_labels_repel_rendered_boxes_and_export(tmp_path, inverted):
    with arc.apply_nature_style():
        fig, ax = plt.subplots(figsize=(3, 2))
        fig.subplots_adjust(right=.63)
        ax.set(yscale="log", ylim=(10, 1) if inverted else (1, 10))
        endpoints = [(9.98, "Reference", arc.GREY_DARK),
                     (9.99, "Focal\nmethod", arc.ACCENT), (9.999, "Alternative", arc.OFF_PALETTE_TEAL)]
        labels = arc.end_of_line_labels(ax, endpoints, min_gap_frac=.02)
        assert [label.get_text() for label in labels] == [text for _, text, _ in endpoints]
        assert all(label.get_position()[0] > 1 and label.get_fontsize() == 6 for label in labels)
        report = export.export_figure(fig, tmp_path / "curves", [schematic()], "A", render_png=False,
                                      bindings=export.FigureBindings(), strict=True, strict_layout=True)
        ascending = [label.get_position()[1] for label in labels]
        assert ascending == sorted(ascending, reverse=inverted)
    assert report["eps_structure"].startswith("passed")
    assert report["layout_check"]["status"] == "passed"


def test_layout_reports_each_collision_kind_and_blocks_strict_export(tmp_path):
    with arc.apply_nature_style():
        fig, ax = plt.subplots()
        ax.text(.5, .5, "First label", transform=ax.transAxes)
        ax.text(.5, .5, "Second label", transform=ax.transAxes)
        ax.text(1, .65, "Spine crossing", ha="center", va="center", transform=ax.transAxes)
        ax.set_ylabel("↑ Accuracy")
        fig.text(1, .75, "Off canvas")
        report = export.check_layout_collisions(fig)
        assert report == {"status": "failed",
                          "text_overlaps": [{"text": "First label", "other_text": "Second label"}],
                          "spine_crossings": [{"text": "Spine crossing", "axes": 1, "spine": "right"}],
                          "canvas_clips": [{"text": "Off canvas", "edges": ["right"]}],
                          "rotated_arrows": [{"text": "↑ Accuracy", "rotation": 90}]}
        stem = tmp_path / "blocked"
        args = (fig, stem, [schematic()], "A")
        options = {"bindings": export.FigureBindings(), "render_png": False, "strict": True}
        with pytest.raises(ValueError, match=r"text_overlaps=1, spine_crossings=1, canvas_clips=1, rotated_arrows=1") as error:
            export.export_figure(*args, **options, strict_layout=True)
        assert all(label in str(error.value) for label in ("First label", "Second label", "Spine crossing",
                                                           "Off canvas", "↑ Accuracy"))
        assert not list(tmp_path.iterdir())
        with pytest.warns(RuntimeWarning, match="rotated_arrows=1.*↑ Accuracy"):
            assert export.export_figure(*args, **options)["layout_check"] == report
        assert stem.with_suffix(".eps").is_file()


def test_layout_respects_tight_export_but_still_blocks_rotated_arrows(tmp_path, monkeypatch):
    # This one-label crop tests the layout exemption, not the EPS raster comparator.
    monkeypatch.setenv("PATH", str(tmp_path))
    fig = plt.figure()
    label = fig.text(1.01, .55, "Outside nominal canvas")
    assert export.check_layout_collisions(fig)["canvas_clips"]
    assert export.check_layout_collisions(fig, bbox_inches=Bbox.from_extents(0, 0, 4, 3))["canvas_clips"]
    args = (fig, tmp_path / "tight", [schematic()], "A")
    assert export.export_figure(*args, render_png=False, bbox_inches="tight", strict_layout=True,
                                bindings=export.FigureBindings(), strict=True)["layout_check"]["status"] == "passed"
    with mpl.rc_context({"savefig.bbox": "tight"}):
        assert export.check_layout_collisions(fig)["canvas_clips"] == []
    label.set(text="▼ Lower", rotation=15)
    report = export.check_layout_collisions(fig, bbox_inches="tight")
    assert report["canvas_clips"] == []
    assert report["rotated_arrows"] == [{"text": "▼ Lower", "rotation": 15}]


def test_layout_rejects_upside_down_arrow():
    fig = plt.figure()
    cue = fig.text(.5, .5, "↑ Accuracy")
    assert export.check_layout_collisions(fig)["status"] == "passed"
    cue.set_rotation(180)
    assert export.check_layout_collisions(fig)["rotated_arrows"] == [{"text": "↑ Accuracy", "rotation": 180}]


def test_layout_excludes_fully_clipped_text(tmp_path):
    fig, ax = plt.subplots()
    ax.set_xlim(0, 1)
    label = ax.text(2, .5, "Clipped", clip_on=True)
    assert export.check_layout_collisions(fig)["status"] == "passed"
    result = export.export_figure(fig, tmp_path / "clipped", [schematic()], "A", render_png=False,
                                  bindings=export.FigureBindings(), strict=True, strict_layout=True)
    assert result["layout_check"]["status"] == "passed"
    label.set_clip_on(False)
    assert export.check_layout_collisions(fig)["canvas_clips"] == [{"text": "Clipped", "edges": ["right"]}]


def test_layout_includes_drawn_ticks_and_excludes_hidden_text_and_leaders():
    with arc.apply_nature_style():
        fig, ax = plt.subplots(figsize=(4, 3))
        ax.set_xticks([.4, .41, 10], ["Tick one", "Tick two", "Outside view"])
        ax.set_xlim(0, 1)
        ax.annotate("Leader label", xy=(1.1, .8), xycoords="axes fraction",
                    xytext=(.3, .8), textcoords="axes fraction", annotation_clip=False,
                    arrowprops={"arrowstyle": "-"})
        ax.annotate("Clipped anchor", xy=(2, .5), xytext=(.5, .5), annotation_clip=True)
        fig.text(.5, .5, " ", rotation=90)
        fig.text(1.2, .5, "↑ Invisible", rotation=90, visible=False)
        fig.text(1.2, .5, "↑ Unpainted", rotation=90, alpha=0)
        report = export.check_layout_collisions(fig)
        assert report["text_overlaps"] == [{"text": "Tick one", "other_text": "Tick two"}]
        assert report["spine_crossings"] == report["canvas_clips"] == report["rotated_arrows"] == []
        ax.spines["right"].set_visible(False)
        ax.text(1, .5, "Hidden spine", ha="center", transform=ax.transAxes)
        assert not export.check_layout_collisions(fig)["spine_crossings"]
        ax.set_axis_off()
        assert export.check_layout_collisions(fig)["status"] == "passed"


def test_layout_works_on_a_bare_figure_and_restores_its_canvas():
    from matplotlib.figure import Figure

    fig = Figure()
    canvas = fig.canvas
    fig.text(.5, .5, "A centered label", ha="center", va="center")
    assert export.check_layout_collisions(fig)["status"] == "passed"
    assert fig.canvas is canvas
