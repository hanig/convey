"""Contract and render checks for the standalone illustration skill."""

import re
from pathlib import Path
from xml.etree import ElementTree as ET

import pymupdf

from test_contracts import canonical_stance, validate_skill


ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "docs/contracts.md"
SKILL = ROOT / "skills/convey-illustration"
REFERENCE = SKILL / "references/diagram-spec-and-checklist.md"
SVG_NS = {"svg": "http://www.w3.org/2000/svg"}


def _palette(path, heading):
    _, separator, remainder = path.read_text(encoding="utf-8").partition(f"## {heading}\n")
    assert separator, f"{path}: missing palette heading"
    section = remainder.split("\n## ", 1)[0]
    return {
        role.strip(): tuple(re.findall(r"`(#[0-9A-Fa-f]{6})`", values))
        for _, role, values, _ in (
            line.split("|") for line in section.splitlines() if line.startswith("|") and "`#" in line
        )
    }


def test_illustration_follows_skill_contract():
    validate_skill(SKILL, canonical_stance(CONTRACTS))


def test_illustration_palette_matches_contract():
    canonical = _palette(CONTRACTS, "Canonical Arc palette")
    expected = {
        role: values for role, values in canonical.items()
        if role.startswith("Pastel schematic container") or role in {"Primary ink", "Connector grey"}
    }
    assert expected
    assert _palette(REFERENCE, "Arc schematic palette") == expected


def test_illustration_combined_layout_recipes():
    recipes = " ".join(REFERENCE.read_text(encoding="utf-8").casefold().split())
    for anchor in (
        "number", "top row", "horizontal", "mechanism band", "multi-omics",
        "regulatory network", "t-bar", "feedback", "readout", "schematic; not to scale",
    ):
        assert anchor in recipes, anchor


def test_illustration_has_no_hard_coded_image_provider():
    # This skill needs no service endpoint, SDK, or credential; check prose and examples.
    provider_detail = re.compile(
        r"\b(?:[a-z][a-z0-9+.-]*://|(?:api|www)\.[a-z0-9.-]+\.[a-z]{2,}\b"
        r"|[a-z0-9_]+_api_key\b|openai\b|openrouter\b|dall[-· ]?e\b|midjourney\b"
        r"|stability[ ._-]ai\b|fal\.ai\b)",
        re.IGNORECASE,
    )
    for path in SKILL.rglob("*"):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # A binary illustration asset is not a runtime provider reference.
        match = provider_detail.search(text)
        assert match is None, f"{path}: hard-coded provider detail {match.group()!r}"


def test_semantic_svg_renders_to_pdf_and_png(tmp_path):
    palette = _palette(REFERENCE, "Arc schematic palette")
    sky, = palette["Pastel schematic container — sky"]
    sage, = palette["Pastel schematic container — sage"]
    ink, = palette["Primary ink"]
    grey, = palette["Connector grey"]
    svg = f'''<svg xmlns="{SVG_NS['svg']}" width="200" height="80" viewBox="0 0 200 80">
  <g id="prepare">
    <rect x="10" y="10" width="62" height="60" rx="6" fill="{sky}"/>
    <text x="20" y="43" font-size="12" fill="{ink}">Prepare</text>
  </g>
  <g id="measure">
    <rect x="126" y="10" width="64" height="60" rx="6" fill="{sage}"/>
    <text x="133" y="43" font-size="12" fill="{ink}">Measure</text>
  </g>
  <g id="established-forward">
    <line x1="72" y1="22" x2="126" y2="22" stroke="{grey}" stroke-width="2"/>
    <polygon points="114,16 126,22 114,28" fill="{grey}"/>
  </g>
  <g id="hypothesized-feedback">
    <path d="M126 60 H120 M114 60 H108 M102 60 H96 M90 60 H84" fill="none" stroke="{grey}" stroke-width="2"/>
    <polygon points="84,54 72,60 84,66" fill="{grey}"/>
  </g>
</svg>'''
    root = ET.fromstring(svg)
    assert root.tag == f"{{{SVG_NS['svg']}}}svg"
    groups = {group.attrib["id"]: group for group in root.findall("svg:g", SVG_NS)}
    assert set(groups) == {"prepare", "measure", "established-forward", "hypothesized-feedback"}
    for entity in ("prepare", "measure"):
        label = groups[entity].find("svg:text", SVG_NS)
        assert label is not None and label.text == entity.capitalize()

    direct_png = tmp_path / "direct.png"
    pdf_path = tmp_path / "diagram.pdf"
    converted_png = tmp_path / "converted.png"
    with pymupdf.open(stream=svg.encode("utf-8"), filetype="svg") as source:
        source[0].get_pixmap().save(direct_png)
        pdf_path.write_bytes(source.convert_to_pdf())
    with pymupdf.open(pdf_path) as pdf:
        assert pdf.is_pdf and len(pdf) == 1
        page = pdf[0]
        assert page.get_text().split() == ["Prepare", "Measure"]
        page.get_pixmap().save(converted_png)

    # Off-shaft pixels distinguish visible arrowheads from merely visible shafts.
    expected_pixels = {
        (20, 20): sky,
        (135, 20): sage,
        (90, 22): grey,  # Solid shaft.
        (116, 25): grey,  # Forward tip.
        (100, 60): grey,  # Dash.
        (105, 60): "#FFFFFF",  # Gap.
        (82, 63): grey,  # Feedback tip.
    }
    for path in (direct_png, converted_png):
        pixels = pymupdf.Pixmap(str(path))
        assert (pixels.width, pixels.height) == (200, 80)
        for xy, hex_color in expected_pixels.items():
            assert pixels.pixel(*xy) == tuple(bytes.fromhex(hex_color[1:])), f"{path.name}: {xy}"
