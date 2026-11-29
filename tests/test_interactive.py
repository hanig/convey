"""Offline contract and structural smoke checks; this suite doesn't execute JavaScript."""

import re
from html.parser import HTMLParser
from pathlib import Path

from test_contracts import canonical_stance, validate_skill


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "convey-interactive"


def test_interactive_skill_is_standalone():
    validate_skill(SKILL, canonical_stance(ROOT / "docs/contracts.md"))
    body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "(references/craft-floor.md)" in body
    for other_owner in ("convey-figure", "convey-illustration", "convey-manuscript"):
        assert f"use {other_owner}" in body.split("---", 2)[1]


def test_interactive_default_needs_no_frontend_toolchain():
    body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "single-file HTML/CSS/JS" in body
    assert "no build step, external CDN, or framework dependency" in body
    assert "honor a framework the user requests" in body
    for path in SKILL.rglob("*"):
        if not path.is_file():
            continue
        assert path.suffix == ".md", f"{path}: the skill ships guidance, not a runtime"
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"https?://|//(?:[\w-]+\.)+[\w-]+\b", text), path
        assert not re.search(r"\b(?:React|Vue|Angular|Svelte|Tailwind|Next\.js|Vite|Webpack)\b", text), path
        assert not re.search(
            r"\b(?:npm|npx|pnpm|yarn|bun)\s+\w+|\bimpeccable\b"
            r"|\b(?:install|download)\b[^.\n]*\bbinary\b",
            text, re.IGNORECASE,
        ), path


def test_interactive_workflow_covers_design_scope_and_inspection():
    body = (SKILL / "SKILL.md").read_text(encoding="utf-8").casefold()
    for guidance in (
        "**read**", "**operate**", "**persuade", "60–75ch",
        "refinement preserves; redesign replaces", "two passes", "4–6 color tokens",
        "1–2 intentional typefaces", "primary interaction", "before coding",
        "1280px", "390px", "exercise actual controls", "change filters", "empty state",
        "error states", "keyboard", "visible focus", "report precisely what remains unverified",
    ):
        assert guidance in body, guidance


def test_interactive_craft_floor():
    craft = (SKILL / "references" / "craft-floor.md").read_text(encoding="utf-8")
    for mode in ("Read", "Operate", "Persuade / Experience"):
        assert f"| {mode} |" in craft
    for guidance in (
        "4.5:1 for text", "3:1 for essential UI", "font-variant-numeric: tabular-nums",
        ":focus-visible", "prefers-reduced-motion", "empty/loading/error", "active-voice",
        "data provenance", "exact values available without hover", "static/data download",
        "SaaS card grids", "nested cards", "Warm-cream/terracotta", "neon-on-black",
        "ALL-CAPS eyebrows", "01/02/03", "Left-accent border strips", "gradient text",
        "fade-up entrances", "Emoji standing in for icons",
    ):
        assert guidance in craft, guidance


def test_interactive_scientific_layout_recipes():
    reference = SKILL / "references/craft-floor.md"
    recipes = " ".join(reference.read_text(encoding="utf-8").casefold().split())
    for anchor in (
        "editorial explainer", "serif", "pill", "svg", "table", "benchmark dashboard",
        "filter rail", "sort", "leaderboard", "bold", "higher", "lower",
    ):
        assert anchor in recipes, anchor


EXPLAINER_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Surface temperature under shade</title>
  <style>
    :root {
      --canvas: #f3f6f8; --paper: #fff; --ink: #222e36;
      --muted-ink: #4d5963; --rule: #8696a2; --focus: #00589d;
    }
    body { margin: 0; background: var(--canvas); color: var(--ink); font: 1rem/1.55 system-ui, sans-serif; }
    main {
      box-sizing: border-box; max-inline-size: 66ch; margin: 2.5rem auto; padding: 2rem;
      background: var(--paper); border-block-start: .25rem solid var(--focus);
    }
    h1 { margin: 0; font: 700 clamp(2rem, 4vw, 2.75rem)/1.12 Georgia, serif; }
    label { margin-inline-end: .5rem; }
    select { font: inherit; color: inherit; border: 1px solid var(--rule); padding: .3rem; }
    :focus-visible { outline: 3px solid var(--focus); outline-offset: 3px; }
    #result-status { color: var(--muted-ink); margin-block: .6rem; }
    table { width: 100%; border-collapse: collapse; text-align: start; }
    th, td { border-block-end: 1px solid var(--rule); padding: .35rem 0; text-align: start; }
    th:last-child, td { text-align: end; }
    td { font-variant-numeric: tabular-nums; }
    @media (max-width: 600px) {
      main { margin: 0; padding: 1.25rem; }
      label { display: block; margin-block-end: .4rem; }
    }
  </style>
</head>
<body>
  <main>
    <h1>How does shade change surface temperature?</h1>
    <p>Compare two synthetic noon readings from the same demonstration. These values illustrate a filter, not a real experiment.</p>
    <label for="surface">Surface</label>
    <select id="surface" disabled>
      <option value="all">All surfaces</option>
      <option value="shade">Shade</option>
      <option value="sun">Full sun</option>
      <option value="partial">Partial shade</option>
    </select>
    <p id="result-status" role="status"></p>
    <table id="measurements">
      <thead><tr><th scope="col">Surface</th><th scope="col">Temperature (°C)</th></tr></thead>
      <tbody>
        <tr data-surface="shade"><th scope="row">Shade</th><td>22.1</td></tr>
        <tr data-surface="sun"><th scope="row">Full sun</th><td>31.8</td></tr>
      </tbody>
    </table>
  </main>
  <script>
    const surface = document.querySelector('#surface');
    const table = document.querySelector('#measurements');
    const status = document.querySelector('#result-status');
    function updateResults() {
      let count = 0;
      for (const row of table.tBodies[0].rows) {
        row.hidden = surface.value !== 'all' && row.dataset.surface !== surface.value;
        if (!row.hidden) count += 1;
      }
      table.hidden = count === 0;
      status.textContent = count === 0
        ? 'No measurements for this surface. Choose another surface.'
        : `${count} ${count === 1 ? 'measurement' : 'measurements'} shown.`;
    }
    surface.addEventListener('change', updateResults);
    surface.disabled = false;
    updateResults();
  </script>
</body>
</html>
"""


class ExplainerMarkup(HTMLParser):
    """Check the fixture's explicit nesting, not general HTML5 validity."""

    def __init__(self):
        super().__init__()
        self.doctypes = []
        self.stack = []
        self.elements = []

    def handle_decl(self, decl):
        self.doctypes.append(decl.lower())

    def handle_starttag(self, tag, attrs):
        self.elements.append(((*self.stack, tag), dict(attrs)))
        if tag not in {"meta", "link", "img", "input", "source", "br", "hr"}:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack and self.stack.pop() == tag, f"misnested </{tag}>"


def explainer_markup():
    page = ExplainerMarkup()
    page.feed(EXPLAINER_HTML)
    page.close()
    assert not page.stack, f"unclosed HTML tags: {page.stack}"
    return page


def test_explainer_is_structured_and_self_contained():
    page = explainer_markup()
    assert page.doctypes == ["doctype html"]
    by_path = dict(page.elements)
    assert by_path[("html",)]["lang"] == "en"
    assert ("html", "head", "title") in by_path
    assert ("html", "head", "style") in by_path
    assert any(attrs.get("name") == "viewport" and "width=device-width" in attrs["content"]
               for path, attrs in page.elements if path == ("html", "head", "meta"))
    assert ("html", "body", "main", "h1") in by_path
    assert ("html", "body", "script") in by_path
    for path, attrs in page.elements:
        assert not {"src", "srcset", "href", "poster", "action"} & attrs.keys(), path
    assert not re.search(r"@import\b|\b(?:url|fetch|import)\s*\(|\bXMLHttpRequest\b|https?://",
                         EXPLAINER_HTML, re.IGNORECASE)


def test_explainer_contains_responsive_accessible_data_styles():
    assert re.search(r":focus-visible\s*\{[^}]*\boutline\s*:\s*[1-9]\d*px\s+solid\b", EXPLAINER_HTML)
    assert re.search(r"\btd\s*\{[^}]*\bfont-variant-numeric\s*:\s*tabular-nums\s*;", EXPLAINER_HTML)
    assert re.search(r"@media\s*\(max-width:\s*\d+px\)\s*\{", EXPLAINER_HTML)


def test_explainer_has_empty_selection_and_explicit_feedback():
    page = explainer_markup()
    main = ("html", "body", "main")
    attrs_at = dict(page.elements)
    assert attrs_at[main + ("label",)]["for"] == attrs_at[main + ("select",)]["id"]
    options = {attrs["value"] for path, attrs in page.elements if path == main + ("select", "option")}
    measured = {attrs["data-surface"] for path, attrs in page.elements
                if path == main + ("table", "tbody", "tr")}
    assert measured and measured <= options
    assert "all" in options and options - measured - {"all"}, "no empty filter choice"
    assert attrs_at[main + ("p",)]["role"] == "status"
    assert "addEventListener('change', updateResults)" in EXPLAINER_HTML
    assert "table.hidden = count === 0" in EXPLAINER_HTML
    assert re.search(r"count === 0\s*\? 'No measurements\b[^']+'", EXPLAINER_HTML)
