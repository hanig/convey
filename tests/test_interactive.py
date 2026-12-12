"""Offline contract and structural smoke checks; this suite doesn't execute JavaScript."""

import re
from html.parser import HTMLParser

import pytest

from test_contracts import ROOT, canonical_stance, validate_skill


SKILL = ROOT / "skills/convey-interactive"
EXAMPLE = ROOT / "examples/interactive/index.html"
TOOLCHAIN_NAMES = {
    "package.json", "package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml",
    "pnpm-workspace.yaml", "yarn.lock", "bun.lock", "bun.lockb", "node_modules",
    ".parcelrc", ".parcel-cache", ".babelrc", ".vite", "bower.json",
}
TOOLCHAIN_CONFIG = re.compile(
    r"(?:[jt]sconfig(?:\.[\w.-]+)?\.json|"
    r"(?:webpack|vite|rollup|parcel|esbuild|rspack|tsup|babel|postcss|tailwind|"
    r"next|nuxt|svelte|astro|gulpfile|gruntfile|build|bundle)"
    r"(?:\.[\w.-]+)?\.(?:[cm]?[jt]sx?))$", re.IGNORECASE,
)
EXTERNAL_ASSET = re.compile(
    r"(?:<(?:script|link|img|iframe|source)\b[^>]*?\s(?:src|href|srcset)\s*=|"
    r"\b(?:url|import|fetch)\s*\(|@import\s+|\b(?:import|from)\s+)"
    r"\s*['\"]?(?:https?:)?//", re.IGNORECASE,
)


def test_interactive_skill_is_standalone():
    validate_skill(SKILL, canonical_stance(ROOT / "docs/contracts.md"))
    body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "(references/craft-floor.md)" in body
    assert (SKILL / "references/craft-floor.md").is_file()
    for other_owner in ("convey-figure", "convey-illustration", "convey-manuscript"):
        assert f"use {other_owner}" in body.split("---", 2)[1]


def test_interactive_default_needs_no_frontend_toolchain():
    for root in (SKILL, EXAMPLE.parent):
        for path in root.rglob("*"):
            assert path.name.casefold() not in TOOLCHAIN_NAMES, f"frontend dependency: {path}"
            assert not TOOLCHAIN_CONFIG.fullmatch(path.name), f"frontend build config: {path}"
            if path.is_file() and path.suffix in {".md", ".html", ".css", ".js"}:
                assert not EXTERNAL_ASSET.search(path.read_text(encoding="utf-8")), (
                    f"external asset reference: {path}"
                )


class ExplainerMarkup(HTMLParser):
    """Check the example's explicit nesting, not general HTML5 validity."""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
            "param", "source", "track", "wbr"}

    def __init__(self, source):
        super().__init__()
        self.doctypes = []
        self.stack = []
        self.elements = []
        self.css = ""
        self.js = ""
        self.feed(source)
        self.close()
        assert not self.stack, f"unclosed HTML tags: {self.stack}"

    def handle_decl(self, decl):
        self.doctypes.append(decl.lower())

    def handle_startendtag(self, tag, attrs):
        self.elements.append(((*self.stack, tag), dict(attrs)))

    def handle_starttag(self, tag, attrs):
        self.handle_startendtag(tag, attrs)
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack and self.stack.pop() == tag, f"misnested </{tag}>"

    def handle_data(self, data):
        if self.stack[-1:] == ["style"]:
            self.css += data
        elif self.stack[-1:] == ["script"]:
            self.js += data

    def attributes(self, tag):
        return [attrs for path, attrs in self.elements if path[-1] == tag]

    def assert_self_contained(self):
        url_attributes = {"src", "href", "xlink:href", "poster", "action", "formaction", "data"}
        css = [self.css]
        for path, attrs in self.elements:
            for attribute in url_attributes & attrs.keys():
                value = (attrs[attribute] or "").strip()
                assert not value or value.startswith(("#", "data:")), (path, attribute, value)
            assert not (attrs.get("srcset") or attrs.get("srcdoc")), path
            css.append(attrs.get("style") or "")
        styles = "\n".join(css)
        assert not re.search(r"@import\b", styles, re.IGNORECASE)
        for _, url in re.findall(r"\burl\(\s*(['\"]?)([^'\")]+)\1\s*\)", styles, re.IGNORECASE):
            assert url.strip().startswith(("#", "data:")), url
        assert not re.search(r"\b(?:fetch|import|WebSocket|EventSource|sendBeacon)\s*\("
                             r"|\b(?:XMLHttpRequest|importScripts)\b|^\s*import\s+[^.(]"
                             r"|\.(?:src|href)\s*=\s*['\"](?:https?:)?//", self.js, re.MULTILINE)


@pytest.fixture(scope="module")
def explainer():
    return ExplainerMarkup(EXAMPLE.read_text(encoding="utf-8"))


def test_explainer_is_structured_and_self_contained(explainer):
    assert explainer.doctypes == ["doctype html"]
    by_path = dict(explainer.elements)
    assert by_path[("html",)]["lang"]
    for path in (("html", "head", "title"), ("html", "head", "style"), ("html", "body", "script")):
        assert path in by_path
    assert any(attrs.get("name") == "viewport" and re.search(r"width\s*=\s*device-width", attrs["content"])
               for attrs in explainer.attributes("meta"))
    assert any(path[:3] == ("html", "body", "main") and path[-1] == "h1" for path in by_path)
    explainer.assert_self_contained()


def test_self_containment_allows_svg_namespaces_but_not_external_svg_assets():
    inline = '<svg xmlns="http://www.w3.org/2000/svg"><use href="#marker"/></svg>'
    ExplainerMarkup(inline).assert_self_contained()
    external = inline.replace("#marker", "https://cdn.example.invalid/icons.svg#marker")
    with pytest.raises(AssertionError):
        ExplainerMarkup(external).assert_self_contained()


def test_explainer_contains_responsive_accessible_data_styles(explainer):
    assert re.search(r":focus-visible[^{}]*\{[^}]*\boutline\s*:\s*(?!none\b|0\b)[\w.]+", explainer.css)
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", explainer.css)
    assert any(re.search(r"(?<![.#\w-])(?:table|td)\b", selector)
               and re.search(r"\bfont-variant-numeric\s*:\s*tabular-nums\b", style)
               for selector, style in rules)
    assert re.search(r"@media\s*\(\s*(?:max-width|width)\s*[:<]", explainer.css)


def test_explainer_has_empty_selection_and_explicit_feedback(explainer):
    select, = explainer.attributes("select")
    assert any(attrs.get("for") == select["id"] for attrs in explainer.attributes("label"))
    options = {attrs["value"] for attrs in explainer.attributes("option")}
    empty = {value for value in options
             if re.search(rf"(?<![\w-])['\"]?{re.escape(value)}['\"]?\s*:\s*\[\s*\]", explainer.js)}
    assert empty and options - empty, "expected both measured and unmeasured filter choices"
    assert any(attrs.get("role") == "status" and attrs.get("id") for _, attrs in explainer.elements)
    assert any(attrs.get("scope") == "col" for attrs in explainer.attributes("th"))
    assert explainer.attributes("noscript")
    assert re.search(r"\.addEventListener\s*\(\s*['\"]change['\"]", explainer.js)
