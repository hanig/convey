"""Regression tests for the separately installable publication-figure skill."""

import csv
import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")

import pytest
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyBboxPatch, Rectangle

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
        return export.export_figure(fig, stem, data_rows(), ("A", "B"), render_png=preview, dpi=120)


def test_arc_palettes_match_contract():
    rows_by_role = {}
    contract = (ROOT / "docs/contracts.md").read_text(encoding="utf-8")
    palette_section = contract.split("## Canonical Arc palette", 1)[1].split("\n## ", 1)[0]
    style = (SKILL / "references/arc-style.md").read_text(encoding="utf-8")
    for line in palette_section.splitlines():
        if values := re.findall(r"`(#[0-9A-F]{6})`", line):
            rows_by_role[line.split("|")[1].strip()] = tuple(values)
            assert line in style
    assert arc.ARC_SEQUENTIAL_TEAL_NAVY == rows_by_role.pop("Sequential teal-to-navy ramp")
    measured = {}
    for role, values in rows_by_role.items():
        if role.startswith("Pastel schematic container — "):
            key = role.split(" — ", 1)[1].replace(" ", "_")
            measured[key] = values[0]
    assert arc.ARC_PASTELS == measured
    assert arc.ARC_PALETTE == {
        role.lower().replace("-", "_").replace(" ", "_"): values if len(values) > 1 else values[0]
        for role, values in rows_by_role.items() if not role.startswith("Pastel schematic container")
    }


@pytest.mark.parametrize(
    "anchors",
    [
        ("umap", "1:1", "centroid", "area", "20/50/80%", "colorbar"),
        ("steps-post", "number at risk", "cox", "hr = 1.0", "hr (95% ci)"),
        ("sensitivity", "arc_sequential_teal_navy", "cell", "4.5:1"),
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


def test_arc_context_and_helpers_are_local():
    previous = mpl.rcParams.copy()
    with arc.arc_style_context():
        assert mpl.rcParams["pdf.fonttype"] == mpl.rcParams["ps.fonttype"] == 42
        assert not mpl.rcParams["pdf.use14corefonts"]
        assert not mpl.rcParams["ps.useafm"]
        assert mpl.rcParams["font.family"] == ["sans-serif"]
        fig, ax = plt.subplots()
        assert fig.patch.get_facecolor() == ax.patch.get_facecolor() == (1, 1, 1, 1)
        assert all(not ax.spines[side].get_visible() for side in ("top", "right"))
        ax.spines["top"].set_visible(True)
        arc.despine(ax)
        assert not ax.spines["top"].get_visible()
        assert ax.spines["left"].get_linewidth() == 0.65
        assert ax.xaxis.get_tick_params()["direction"] == ax.yaxis.get_tick_params()["direction"] == "out"
        label = arc.add_panel_label(ax, "B")
        assert label.get_text() == "B"
        assert label.get_fontweight() == "bold" and label.get_ha() == "left" and label.xy == (0, 1)
    assert mpl.rcParams == previous


def test_font_fallback_warns_when_neither_preferred_font_is_available(monkeypatch):
    searched = []

    def unavailable(family, *, fallback_to_default):
        assert not fallback_to_default
        searched.append(family)
        raise ValueError(family)

    monkeypatch.setattr(arc.font_manager, "findfont", unavailable)
    with pytest.warns(RuntimeWarning, match="Neither Arial nor Helvetica.*DejaVu Sans"):
        with arc.arc_style_context():
            assert mpl.rcParams["font.sans-serif"][0] == "DejaVu Sans"
    assert searched == ["Arial", "Helvetica"]


def test_schematic_and_data_export_pdf_eps_tsv_and_pdf_render(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    stem = tmp_path / "nested" / "fig.1"
    report = figure_package(stem)
    assert report == {
        "panel_completeness": "passed", "tsv_structure": "passed",
        "pdf_structure": "passed (all page fonts embedded; no Type 3 fonts)",
        "eps_structure": "passed (Type 42 font headers)", "eps_visual_check": "untested",
    }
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
    result = export.export_figure(fig, stem, [schematic()], ("A",), render_png=False)
    assert result["eps_visual_check"] == "untested"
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
    with pytest.raises(ValueError, match=r"Partial transparency.*tint\(\)"):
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


def validate_cli(script, stem, *args):
    return subprocess.run([sys.executable, str(script), "--validate", str(stem), *args],
                          cwd=stem.parent, capture_output=True, text=True, check=False)


def test_tsv_literal_double_quotes_round_trip_through_cli(tmp_path):
    stem = tmp_path / "quoted"
    rows = [row(panel='"A"', series='method "A"', record="interval", item='5" ruler',
                quantity="ci_low", value="0.690", unit="µm", note='95% CI (bootstrap "BCa")')]
    report = export.export_figure(plt.figure(), stem, rows, ('"A"',), render_png=False)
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
