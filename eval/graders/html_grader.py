"""Static HTML self-containment, control wiring and source-hygiene checks."""

import re
from collections import Counter
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

from . import INTEGRITY, check, result

_REMOTE = re.compile(r"^(?:https?:)?//", re.I)
_CSS_REMOTE = re.compile(r"(?:\burl\(\s*['\"]?|@import\s+['\"])((?:https?:)?//[^\s)'\";]+)", re.I)
_MOTION = re.compile(r"(?:^|[;{])\s*(?:-webkit-)?(?:animation|transition)(?:-[a-z-]+)?\s*:\s*([^;}]+)", re.I)
_NO_MOTION = re.compile(r"(?:none|0m?s)(?:\s*!\s*important)?", re.I)
_MOTION_ELEMENTS = {"animate", "animatetransform", "animatemotion", "set", "video", "marquee"}
_REDUCED = re.compile(r"@media\b[^{}]*\(\s*prefers-reduced-motion(?:\s*:\s*reduce)?\s*\)", re.I)
_HOME = re.compile(
    r"(?:(?<![\w./-])|(?<=file://))/(?:Users|home)/[^/\s'\"<>]+"
    r"|(?<![\w./-])[a-z]:[\\/]+Users[\\/]+[^\\/\s'\"<>]+", re.I,
)
_ASSET_ATTRS = {
    "script": ("src",), "link": ("href",), "img": ("src", "srcset"),
    "source": ("src", "srcset"), "audio": ("src",), "video": ("src", "poster"),
    "iframe": ("src",), "embed": ("src",), "object": ("data",),
    "image": ("href", "xlink:href"), "use": ("href", "xlink:href"),
}
_RUNTIME = "unverified (static HTMLParser cannot execute JavaScript; use browser check)"


class _Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = Counter()
        self.ids = Counter()
        self.labels = []
        self.comments = []
        self.remote = []
        self.css = []
        self.in_style = False
        self.local_stylesheet = False

    def handle_comment(self, data):
        self.comments.append(self.getpos()[0])

    def handle_starttag(self, tag, attrs):
        self.tags[tag] += 1
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids[attrs["id"]] += 1
        if tag == "label" and attrs.get("for"):
            self.labels.append(attrs["for"])
        for attr in _ASSET_ATTRS.get(tag, ()):
            value = (attrs.get(attr) or "").strip()
            # Treat even a secondary responsive URL as a network dependency.
            candidates = re.split(r",\s*", value) if attr == "srcset" else [value]
            if any(_REMOTE.match(url) for url in candidates):
                self.remote.append({"element": f"{tag}[{attr}]", "line": self.getpos()[0]})
        if tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower().split():
            href = (attrs.get("href") or "").strip()
            if href and not _REMOTE.match(href):
                self.local_stylesheet = True
        if attrs.get("style"):
            self.css.append(attrs["style"])
        if tag == "style":
            self.in_style = True

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.css.append(data)


def grade_html(path):
    report = result()
    report["runtime_js_behavior"] = _RUNTIME
    integrity = report[INTEGRITY]
    integrity["browser_controls"] = check("unverified", _RUNTIME)
    try:
        source = Path(path).read_text(encoding="utf-8-sig")
        doc = _Document()
        doc.feed(source)
        doc.close()
        if not doc.tags or "\0" in source:
            raise ValueError("No recognizable HTML elements or source contains NUL")
    except (OSError, ValueError) as exc:
        integrity["html_markup"] = check("fail", str(exc))
        return report
    integrity["html_markup"] = check("pass", "Parsed start tags; not a complete HTML validity check.")
    controls = {"duplicate_ids": sorted(key for key, count in doc.ids.items() if count > 1),
                "dangling_label_targets": sorted(set(doc.labels) - doc.ids.keys())}
    integrity["static_control_wiring"] = check("fail" if any(controls.values()) else "pass", controls)
    css = re.sub(r"/\*.*?\*/", "", ";".join(doc.css), flags=re.S)
    css_assets = len(_CSS_REMOTE.findall(css))
    integrity["offline_self_containment"] = check("fail" if doc.remote or css_assets else "pass", {
        "external_asset_elements": doc.remote, "external_css_urls": css_assets,
        "scope": "Static network asset references only; no JavaScript execution.",
    })
    integrity["html_comments"] = check("fail" if doc.comments else "pass", {"lines": doc.comments})
    # Report locations only; no excerpt that could re-expose a local path.
    lines = [number for number, line in enumerate(source.splitlines(), 1) if _HOME.search(unescape(line))]
    integrity["local_home_paths"] = check("fail" if lines else "pass", {"lines": lines})
    declarations = (value.strip() for value in _MOTION.findall(css))
    motion_indicators = {
        "static_motion_declaration": any(value and not _NO_MOTION.fullmatch(value) for value in declarations),
        "native_motion_element_present": not _MOTION_ELEMENTS.isdisjoint(doc.tags),
        "local_stylesheet_present": doc.local_stylesheet,
        "script_present": bool(doc.tags["script"]),
    }
    needs_browser = any(motion_indicators.values())
    integrity["reduced_motion"] = check("unverified" if needs_browser else "not applicable", {
        **motion_indicators,
        "static_reduced_motion_query": bool(_REDUCED.search(css)),
        "note": "Verify effective reduced-motion behavior in a browser; static markup is not a runtime check."
                if needs_browser else "No motion declarations (except pure none/zero), motion elements, local stylesheet or script.",
    })
    return report
