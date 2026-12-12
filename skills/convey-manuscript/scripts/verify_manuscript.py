#!/usr/bin/env python3
"""Check delivered Markdown/LaTeX source; do not certify scientific accuracy.

The Markdown reader handles common scholarly markup, not every renderer extension.
Unknown markup in cosmetic comparisons is retained rather than guessed away.
Home-directory paths with spaces in the username are detected when quoted or when
spaces are escaped with a backslash. Bare spaces in unquoted paths are ambiguous
with prose such as "and/or" and are not treated as part of a path.
"""

import argparse
from bisect import bisect_right
from collections import Counter
import csv
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
import difflib
import html
import json
from pathlib import Path
import re
import string
import sys


INVENTORY_NOTE = (
    "Advisory inventory aid: an unchanged numeric multiset does not prove "
    "semantic or group-assignment preservation. Counts ignore order and context; "
    "comments and code blocks are excluded."
)
TSV_NOTE = (
    "Advisory TSV cross-check: membership only; not a check of panel-to-value "
    "assignment, figure number, units, rounding, or scientific meaning. "
    "Prose can legitimately contain values absent from the TSV."
)
COSMETIC_NOTE = (
    "Compares visible text under supported Markdown syntax and whitespace normalization; "
    "not rendered output, link targets, or the semantics of formatting."
)

# Consume the separator if present; don't backtrack into it to manufacture indentation.
_QUOTE_MARKER = r"[ ]{0,3}>(?:[ \t]|(?![ \t]))"
_QUOTE_PREFIX = rf"(?:{_QUOTE_MARKER})*"
_QUOTE = re.compile(_QUOTE_PREFIX)
_LIST_MARKER = r"(?:[-+*]|[0-9]{1,9}[.)])[ \t]+"
_FENCE = (
    rf"^(?P<quote>{_QUOTE_PREFIX})(?P<indent>[ ]{{0,3}})(?P<list_marker>{_LIST_MARKER})?"
    r"(?:(?P<backticks>`{3,})[^`\n]*|(?P<tildes>[~]{3,})[^\n]*)$"
)
_INDENT = re.compile(r"[ \t]*")
_LIST_ITEM = re.compile(r"[ \t]*(?:[-+*]|[0-9]{1,9}[.)])([ \t]+)")
_THEMATIC = re.compile(r"^[ ]{0,3}(?:(?:-[ \t]*){3,}|(?:[*][ \t]*){3,}|(?:_[ \t]*){3,})$")
_EVENTS = re.compile(
    rf"(?P<fence>{_FENCE})|(?P<indented>^(?P<indent_quote>{_QUOTE_PREFIX})(?:[ ]{{4}}|[ ]{{0,3}}\t))|"
    r"(?P<comment><!--)|(?P<ticks>`+)", re.M
)
_TEX_START = r"\\begin\{(?P<environment>verbatim\*?|Verbatim|lstlisting|minted)\}"
_TEX_VERB = r"\\verb\*?(?P<delimiter>[^\w\s])(?P<literal>[^\n]*?)(?P=delimiter)"
_TEX_EVENTS = re.compile(
    rf"(?P<comment><!--)|(?P<tex_code>{_TEX_START})|(?P<tex_verb>{_TEX_VERB})", re.M
)
_TICKS = re.compile(r"`+")
_BLOCK_BREAK = (
    rf"(?:[ \t]*(?=\n|$)|[ ]{{0,3}}(?:>|#{{1,6}}[ \t]|`{{3,}}|[~]{{3,}}|{_LIST_MARKER}))"
)
_PATH_ROOT = r"/(?:Users|home)/"
_PATH_WORD = r"""[^\s/\\"'`<>()\[\]{},;:]+"""
_LOCAL_PATH = re.compile(
    rf"(?:(?<![\w./-])|(?<=file://)){_PATH_ROOT}{_PATH_WORD}(?:\\ {_PATH_WORD})*/"
    rf'''|"(?:file://)?{_PATH_ROOT}[^"\r\n/]+/[^"\r\n]*"'''
    rf"""|'(?:file://)?{_PATH_ROOT}[^'\r\n/]+/[^'\r\n]*'"""
)
_ATX = re.compile(r"^[ ]{0,3}(#{1,6})(?:[ \t]+|$)(.*)$")
_SETEXT = re.compile(r"^[ ]{0,3}(=+|-+)[ \t]*$")
_TEX_HEADING = re.compile(r"^\s*\\(chapter|section|subsection|subsubsection)\*?\s*\{([^{}]+)\}")
_TEX_LEVEL = {"chapter": 0, "section": 1, "subsection": 2, "subsubsection": 3}
_REBUTTAL = re.compile(
    r"^[ \t*_]*(?:\d+[.)][ \t]+)?(?:author(?:s['’]?|['’]s)?\s+)?"
    r"(?:rebuttal|(?:responses?|reply|replies)\s+to\s+(?:the\s+)?reviewers?|"
    r"author(?:s['’]?|['’]s)?\s+responses?|response\s+letter|point[-–— ]by[-–— ]point|"
    r"reviewer\s*#?\s*\d+|change\s*log)\b", re.I
)
_REVIEWER_QUOTE = re.compile(r"^[*_'\"“ \t]*Reviewer\b", re.I)
_REVISION_PHRASES = (
    "In this revised version", "In this revision", "As requested by the reviewer",
    "As suggested by the reviewer", "Per the reviewer's request",
)
_REVISION_GAP = r"[ \t*_]+|[ \t*_]*\n[ \t*_]*"
_REVISION = re.compile(
    r"\b(?:" + "|".join(
        rf"(?:{_REVISION_GAP})".join(word.replace("'", "['’]") for word in phrase.split())
        for phrase in _REVISION_PHRASES
    ) + r")\b", re.I
)

_NUMBER_TOKEN = r"[+\-−]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+\-−]?[0-9]+)?"
_NUMBER = re.compile(rf"(?<![\w.]){_NUMBER_TOKEN}(?:[ \t]*\\?%|(?!\w|\.[0-9]))")
_INVENTORY_MARKUP = re.compile(
    r"(?P<latex_cite>\\cite[tp]?\*?(?:\s*\[[^\]\n]*\])*\s*\{(?P<cite_keys>[^{}]+)\})"
    r"|(?P<pandoc>\[[^\[\]\n]*?(?<!\w)@[\w][^\[\]\n]*\])"
    r"|(?P<numeric_cite>\[[ \t]*[0-9]+(?:[ \t]*[-–−,;][ \t]*[0-9]+)*[ \t]*\](?![\[(]))"
    r"|(?:\\(?P<ref_kind>label|ref|eqref)\s*\{(?P<ref_key>[^{}]+)\})"
    r"|(?P<anchor>\{#[^\s{}]+\})"
    r"|\](?P<fragment>\(#[^\s()]+\))"
    r"|(?P<url>https?://[^\s<>\[\]{}\\\"']+)", re.I
)
_PANDOC_KEY = re.compile(r"(?<!\w)@(\w+(?:[:.#$%&+?<>/\-~]+\w+)*)")
_PANEL = re.compile(r"\b(?:fig(?:ure|\.)?[ \t]+\d+[ \t]*(?:\(([a-z])\)|([a-z]))|panel[ \t]+([a-z]))(?!\w)", re.I)
_TSV_FIELDS = {"panel", "series", "record", "item", "quantity", "value", "unit", "note"}


@dataclass(frozen=True)
class Finding:
    file: str
    line: int
    snippet: str
    rule: str


@dataclass(frozen=True)
class _Region:
    start: int
    end: int
    kind: str
    visible: str = ""


def _escaped(text: str, start: int) -> bool:
    current = start
    while current > 0 and text[current - 1] == "\\":
        current -= 1
    return (start - current) % 2 == 1


def _fenced_region(text: str, opening: re.Match) -> _Region:
    depth = opening["quote"].count(">")
    delimiter = opening["backticks"] or opening["tildes"]
    list_indent = len((opening["indent"] + opening["list_marker"]).expandtabs(4)) if opening["list_marker"] else 0
    closing = re.compile(rf"[ ]{{0,3}}{re.escape(delimiter[0])}{{{len(delimiter)},}}[ \t]*")
    pos = min(len(text), opening.end() + 1)
    lines = []
    while pos < len(text):
        end = text.find("\n", pos)
        end = len(text) if end < 0 else end + 1
        line = text[pos:end]
        if depth:
            quote = re.match(rf"(?:{_QUOTE_MARKER}){{{depth}}}", line)
            if quote is None:
                break
            line = line[quote.end():]
        if list_indent and line.strip():
            line = line.expandtabs(4)
            if not line.startswith(" " * list_indent):
                break
            line = line[list_indent:]
        pos = end
        if closing.fullmatch(line.rstrip("\r\n")):
            break
        lines.append(line)
    return _Region(opening.start(), pos, "fence", "\n" + "".join(lines) + "\n")


def _preceding_line(text: str, start: int) -> tuple[int, str]:
    previous = text.rfind("\n", 0, start - 1) + 1
    return previous, text[previous:start - 1]


def _list_content_indent(text: str, start: int, width: int, quote_prefix: re.Pattern) -> int:
    """Find a containing list item, allowing lazy lines of its paragraph."""
    paragraph_indent = width
    while start and width:
        start, line = _preceding_line(text, start)
        quote = quote_prefix.match(line)
        if quote is None:
            break
        line = line[quote.end():]
        if not line.strip():
            width = paragraph_indent
            continue
        if (item := _LIST_ITEM.match(line)) and not _THEMATIC.fullmatch(line):
            marker_end = len(line[:item.start(1)].expandtabs(4))
            padding = len(item[0].expandtabs(4)) - marker_end
            content_indent = marker_end + (padding if padding <= 4 else 1)
            if content_indent <= width:
                return content_indent
        indent = len(_INDENT.match(line)[0].expandtabs(4))
        paragraph_indent = min(paragraph_indent, indent)
        if (re.match(_BLOCK_BREAK, line) or _THEMATIC.fullmatch(line) or _SETEXT.fullmatch(line)
                or line.lstrip().startswith("<!--")):
            width = paragraph_indent
    return 0


def _paragraph_after(line: str, in_paragraph: bool) -> bool:
    line = line.rstrip("\r")
    # A Setext underline only terminates an existing paragraph; bare '=' is prose.
    return bool(line.strip() and not (_ATX.match(line) or _THEMATIC.fullmatch(line)
                                      or (in_paragraph and _SETEXT.fullmatch(line))))


def _indented_region(text: str, start: int, prefix: str) -> _Region | None:
    depth = prefix.count(">")
    quote_prefix = re.compile(rf"(?:{_QUOTE_MARKER}){{{depth}}}")
    width = len(_INDENT.match(text, start + len(prefix))[0].expandtabs(4))
    required = 4 + _list_content_indent(text, start, width, quote_prefix)
    if width < required:
        return None
    pos = start
    lines = []
    while pos < len(text):
        end = text.find("\n", pos)
        end = len(text) if end < 0 else end + 1
        quote = quote_prefix.match(text, pos, end)
        if quote is None:
            break
        line = text[quote.end():end].expandtabs(4)
        if not line.strip():
            lines.append("\n")
        elif line.startswith(" " * required):
            lines.append(line[required:])
        else:
            break
        pos = end
    return _Region(start, pos, "fence", "\n" + "".join(lines) + "\n")


def _inline_block(text: str, start: int) -> tuple[int, str]:
    line_start = text.rfind("\n", 0, start) + 1
    quote_depth = _QUOTE.match(text, line_start)[0].count(">")
    prefix = rf"(?:{_QUOTE_MARKER}){{{quote_depth}}}" if quote_depth else ""
    pattern = rf"\n(?:{prefix}{_BLOCK_BREAK}|(?!{prefix}))" if prefix else r"\n" + _BLOCK_BREAK
    match = re.compile(pattern).search(text, start)
    return (match.start() if match else len(text)), prefix


def _regions(text: str, *, latex: bool) -> list[_Region]:
    """Find code and comments in source order so their delimiters don't mask each other."""
    regions = []
    pos = 0
    inline_end, quote_prefix = 0, ""
    paragraph_cursor, paragraph_depth, in_paragraph = 0, 0, False
    events = _TEX_EVENTS if latex else _EVENTS
    while match := events.search(text, pos):
        start, pos = match.span()
        if match["comment"]:
            if _escaped(text, start):
                continue
            close = text.find("-->", pos)
            region = _Region(start, len(text) if close < 0 else close + 3, "comment")
        elif latex:
            if _escaped(text, start):
                continue
            if match["tex_verb"]:
                region = _Region(start, pos, "code", match["literal"])
            else:
                close = re.search(r"\\end\{" + re.escape(match["environment"]) + r"\}", text[pos:])
                region = _Region(start, pos + close.end() if close else len(text), "fence")
        elif match["fence"]:
            region = _fenced_region(text, match)
        elif match["indented"]:
            # Advance only through complete lines outside already consumed blocks.
            while (end := text.find("\n", paragraph_cursor, start)) >= 0:
                quote = _QUOTE.match(text, paragraph_cursor, end)
                depth = quote[0].count(">")
                in_paragraph = _paragraph_after(text[quote.end():end], in_paragraph and depth <= paragraph_depth)
                paragraph_cursor, paragraph_depth = end + 1, depth
            prefix = match["indent_quote"]
            if in_paragraph and prefix.count(">") <= paragraph_depth:
                continue  # An indented code block cannot interrupt a paragraph in its container.
            region = _indented_region(text, start, prefix)
            if region is None:
                continue
        else:
            if _escaped(text, start):
                # An escaped backtick can still be followed by a real opening run.
                pos = start + 1
                continue
            if pos > inline_end:
                inline_end, quote_prefix = _inline_block(text, pos)
            close = next((tick for tick in _TICKS.finditer(text, pos, inline_end)
                          if len(tick[0]) == len(match[0])), None)
            if close is None:
                continue
            visible = text[pos:close.start()]
            if quote_prefix:
                visible = re.sub(r"\n" + quote_prefix, "\n", visible)
            visible = visible.replace("\n", " ")
            if visible.startswith(" ") and visible.endswith(" ") and visible.strip(" "):
                visible = visible[1:-1]
            region = _Region(start, close.end(), "code", visible)
        regions.append(region)
        pos = region.end
        if not latex:
            if region.kind == "fence":
                paragraph_cursor, in_paragraph = pos, False
            elif region.kind == "comment":
                line_start = text.rfind("\n", 0, start) + 1
                quote = _QUOTE.match(text, line_start, start)
                if re.fullmatch(r"[ ]{0,3}", text[quote.end():start]):
                    # A standalone HTML comment is a block, even if it spans lines.
                    newline = text.find("\n", pos)
                    paragraph_cursor, in_paragraph = (len(text) if newline < 0 else newline + 1), False
    return regions


def _blank(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def _masked(text: str, regions: list[_Region], *, keep_comments: bool = False,
            show_inline: bool = False) -> str:
    parts = []
    end = 0
    for region in regions:
        if keep_comments and region.kind == "comment":
            continue
        replacement = region.visible if show_inline and region.kind == "code" else _blank(text[region.start:region.end])
        parts.extend((text[end:region.start], replacement))
        end = region.end
    return "".join(parts) + text[end:]


def _body_prose(prose: str, *, latex: bool) -> str:
    """Mask response sections until a heading at or above the response heading."""
    response_level = None
    reviewer_quote = False
    previous_quote_text = False
    lines = prose.splitlines(keepends=True)
    result = []
    for i, line in enumerate(lines):
        heading = None
        prefix = _QUOTE.match(line)[0]
        if latex and (match := _TEX_HEADING.match(line)):
            heading = (_TEX_LEVEL[match[1]], match[2])
        elif not latex and not prefix:
            if match := _ATX.match(line.rstrip("\r\n")):
                heading = (len(match[1]), match[2])
            elif (line.strip() and not _SETEXT.match(line.rstrip("\r\n"))
                  and i + 1 < len(lines) and (match := _SETEXT.match(lines[i + 1].rstrip("\r\n")))):
                heading = (1 if match[1][0] == "=" else 2, line)
        if heading:
            level, title = heading
            if response_level is not None and level <= response_level:
                response_level = None
            if response_level is None and _REBUTTAL.match(title):
                response_level = level
        if prefix:
            reviewer_quote = reviewer_quote or bool(_REVIEWER_QUOTE.match(line[len(prefix):]))
        elif not (reviewer_quote and previous_quote_text and not heading and not re.match(_BLOCK_BREAK, line)):
            reviewer_quote = False
        previous_quote_text = bool(line[len(prefix):].strip())
        result.append(_blank(line) if response_level is not None or reviewer_quote else line)
    return "".join(result)


def check_hygiene(text: str, *, file: str = "<source>", mode: str = "auto",
                  latex: bool = False) -> list[Finding]:
    """Return ordered, line-level findings without reading or writing any files."""
    if mode not in {"auto", "manuscript", "rebuttal"}:
        raise ValueError(f"unknown mode: {mode}")
    regions = _regions(text, latex=latex)
    hits = [(region.start, "html_comment") for region in regions if region.kind == "comment"]
    hits.extend((match.start(), "local_path") for match in
                _LOCAL_PATH.finditer(_masked(text, regions, keep_comments=True)))
    if mode != "rebuttal":
        prose = _masked(text, regions)
        if mode == "auto":
            prose = _body_prose(prose, latex=latex)
        code = [region for region in regions if region.kind != "comment"]
        hits.extend((match.start(), "revision_narration") for match in _REVISION.finditer(prose)
                    if not any(match.start() < region.end and region.start < match.end() for region in code))
    lines = text.split("\n")
    starts = [0, *(match.end() for match in re.finditer("\n", text))]
    return [Finding(file, line, lines[line - 1].rstrip("\r"), rule)
            for offset, rule in sorted(hits) for line in [bisect_right(starts, offset)]]


_LINK = re.compile(r"!?\[([^\[\]\n]*)\]\((?:\\.|[^()\n]|\([^()\n]*\))*\)")
_LINK_DEF = re.compile(
    r"^[ ]{0,3}\[([^\[\]\n]+)\]:[ \t]*(?:<[^<>\n]+>|\S+)(?:[ \t]+(?:\"[^\"\n]*\"|'[^'\n]*'|\([^()\n]*\)))?[ \t]*$",
    re.M,
)
_REF_LINK = re.compile(r"!?\[([^\[\]\n]+)\](?:\[([^\[\]\n]*)\])?")
_EMPHASIS = tuple(re.compile(pattern) for pattern in (
    r"(?<!\*)(\*{1,3})(?![\s*])([^\n]+?)(?<![\s*])\1(?!\*)",
    r"(?<!\w)(_{1,3})(?![\s_])([^\n]+?)(?<![\s_])\1(?!\w)",
    r"(?<![~])([~]{2})(?![\s~])([^\n]+?)(?<![\s~])\1(?![~])",
))
_TABLE_RULE = re.compile(r"^[ ]{0,3}\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?$")


def _normalize_blocks(text: str) -> str:
    lines = text.split("\n")
    in_table = False
    for i, line in enumerate(lines):
        previous = lines[i - 1] if i else ""
        if "|" in line and _TABLE_RULE.fullmatch(line) and "|" in previous:
            lines[i - 1] = previous.replace("|", " ")
            lines[i] = ""
            in_table = True
        elif in_table and "|" in line:
            lines[i] = line.replace("|", " ")
        else:
            in_table = False
            if (_THEMATIC.fullmatch(line) or (_SETEXT.fullmatch(line) and previous.strip()
                                             and not _ATX.match(previous))):
                lines[i] = ""
    return "\n".join(lines)


def visible_tokens(text: str, *, latex: bool = False) -> list[str]:
    """Conservatively normalize common Markdown constructs, then split on whitespace."""
    if latex:
        # Do not guess what arbitrary TeX macros render.
        return text.split()
    literal = []
    sentinel = "\x00"
    while sentinel in text:
        sentinel += "\x00"

    def protect(value: str) -> str:
        literal.append(value)
        return f"{sentinel}{len(literal) - 1}{sentinel}"

    parts = []
    offset = 0
    for region in _regions(text, latex=False):
        parts.append(text[offset:region.start])
        if region.kind == "fence":
            parts.append("\n" + protect(region.visible) + "\n")
        elif region.kind == "code":
            parts.append(protect(region.visible))
        offset = region.end
    parts.append(text[offset:])
    text = "".join(parts)
    # Protect escapes before stripping markup so literal punctuation isn't treated as syntax.
    text = re.sub(r"\\([" + re.escape(string.punctuation) + r"])", lambda m: protect(m[1]), text)
    text = text.replace("\\\n", "\n")
    definitions = {" ".join(m[1].casefold().split()) for m in _LINK_DEF.finditer(text)}
    text = _LINK_DEF.sub("", text)
    text = _LINK.sub(r"\1", text)
    text = _REF_LINK.sub(lambda m: m[1] if " ".join((m[2] or m[1]).casefold().split()) in definitions
                         else m[0], text)
    text = re.sub(r"<((?:https?://|mailto:)[^<>\s]+)>", r"\1", text)
    text = _normalize_blocks(re.sub(r"^" + _QUOTE_PREFIX, "", text, flags=re.M))
    text = re.sub(r"^[ ]{0,3}[-+*][ \t]+", "", text, flags=re.M)
    text = re.sub(r"^[ ]{0,3}([0-9]+)[.)]([ \t]+)", r"\1\2", text, flags=re.M)
    text = re.sub(r"^[ ]{0,3}#{1,6}(?:[ \t]+|$)([^\n]*)",
                  lambda m: re.sub(r"[ \t]+(?:#+|\{#[^\s{}]+\})[ \t]*$", "", m[1]), text, flags=re.M)
    while True:
        previous = text
        for emphasis in _EMPHASIS:
            text = emphasis.sub(r"\2", text)
        if text == previous:
            break
    text = re.sub(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]+);",
                  lambda m: html.unescape(m[0]), text)
    text = re.sub(re.escape(sentinel) + r"([0-9]+)" + re.escape(sentinel),
                  lambda m: literal[int(m[1])], text)
    return text.split()


def cosmetic_diff(before: str, after: str, *, before_name: str = "before", after_name: str = "after",
                  before_latex: bool = False, after_latex: bool = False) -> list[str]:
    """Return unified hunks with one non-whitespace token per line (empty if unchanged)."""
    return list(difflib.unified_diff(visible_tokens(before, latex=before_latex),
                                     visible_tokens(after, latex=after_latex),
                                     fromfile=before_name, tofile=after_name, lineterm=""))


def _trim_url(url: str) -> str:
    url = url.rstrip(".,;:!?")
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1].rstrip(".,;:!?")
    return url


def _inventory_prose(text: str, *, latex: bool) -> str:
    return _masked(text, _regions(text, latex=latex), show_inline=True)


def inventory(text: str, *, latex: bool = False) -> dict[str, Counter]:
    """Return multisets of raw numeric spellings, citation keys, refs/labels and URLs."""
    return _inventory(_inventory_prose(text, latex=latex))


def _inventory(prose: str) -> dict[str, Counter]:
    counts = {key: Counter() for key in ("numbers", "citations", "labels_refs", "urls")}

    def collect(match: re.Match) -> str:
        if match["latex_cite"]:
            counts["citations"].update(key.strip() for key in match["cite_keys"].split(",") if key.strip())
        elif match["pandoc"]:
            counts["citations"].update(_PANDOC_KEY.findall(match[0]))
        elif match["numeric_cite"]:
            counts["citations"][re.sub(r"\s+", "", match[0])] += 1
        elif match["url"]:
            counts["urls"][_trim_url(match[0])] += 1
        elif match["anchor"] or match["fragment"]:
            counts["labels_refs"][match["anchor"] or match["fragment"]] += 1
        else:
            counts["labels_refs"][f"\\{match['ref_kind']}{{{match['ref_key']}}}"] += 1
        return _blank(match[0])

    counts["numbers"].update(_NUMBER.findall(_INVENTORY_MARKUP.sub(collect, prose)))
    return counts


def inventory_diff(before: str, after: str, *, before_latex: bool = False,
                   after_latex: bool = False) -> dict:
    old, new = inventory(before, latex=before_latex), inventory(after, latex=after_latex)
    return {"advisory": INVENTORY_NOTE, "changes": {
        key: {"removed": dict(old[key] - new[key]), "added": dict(new[key] - old[key])}
        for key in old
    }}


def _value(text: str) -> Decimal:
    return Decimal(text.removesuffix("%").removesuffix("\\").strip().replace("−", "-"))


def tsv_cross_check(text: str, rows: list[dict[str, str]], *, latex: bool = False) -> dict:
    """Compare prose inventory against the union of panels and values in TSV rows."""
    values = set()
    for row in rows:
        try:
            value = _value(row["value"].strip())
            if value.is_finite():
                values.add(value)
        except InvalidOperation:
            continue  # Convey schematics and missing values can use NA.
    panels = {row["panel"].strip().upper() for row in rows if row["panel"].strip()}
    prose = _inventory_prose(text, latex=latex)
    callouts = {match[0]: (match[1] or match[2] or match[3]).upper() for match in _PANEL.finditer(prose)}
    numbers = _inventory(_PANEL.sub(" ", prose))["numbers"]
    return {
        "advisory": TSV_NOTE, "tsv_values": sorted(str(value) for value in values),
        "tsv_panels": sorted(panels),
        "numbers_present": sorted(number for number in numbers if _value(number) in values),
        "numbers_not_found": sorted(number for number in numbers if _value(number) not in values),
        "panel_callouts_present": sorted(callout for callout, panel in callouts.items() if panel in panels),
        "panel_callouts_not_found": sorted(callout for callout, panel in callouts.items() if panel not in panels),
    }


def _read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t", strict=True)
        if set(reader.fieldnames or ()) != _TSV_FIELDS or len(reader.fieldnames) != len(_TSV_FIELDS):
            raise ValueError(f"{path}: expected Convey TSV fields: panel, series, record, item, quantity, value, unit, note")
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}:{reader.line_num}: incorrect field count")
            rows.append(row)
        return rows


def _print_report(report: dict) -> None:
    for finding in report["findings"]:
        severity = " (advisory)" if report["advisory_only"] else ""
        print(f"{finding['file']}:{finding['line']}: {finding['rule']}{severity}: {finding['snippet']}")
    if not report["findings"]:
        print("No source-hygiene findings.")
    if "cosmetic" in report:
        result = report["cosmetic"]
        print(result["message"])
        print(result["scope"])
        if result["diff"]:
            print("\n".join(result["diff"]))
    if "inventory" in report:
        result = report["inventory"]
        print(result["advisory"])
        for name, changes in result["changes"].items():
            print(f"{name}: {json.dumps(changes, ensure_ascii=False, sort_keys=True)}")
    for result in report.get("tsv", []):
        print(f"{result['file']}: {result['advisory']}")
        for key, value in result.items():
            if key not in {"file", "advisory"}:
                print(f"  {key}: {json.dumps(value, ensure_ascii=False)}")


class _UsageError(ValueError):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _UsageError(message)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    parser = _Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("files", nargs="*", type=Path, help="delivered Markdown or LaTeX UTF-8 files")
    parser.add_argument("--mode", choices=("auto", "manuscript", "rebuttal"), default="auto",
                        help="revision-narration scope (default: auto-detect rebuttal sections)")
    parser.add_argument("--advisory-only", action="store_true", help="do not fail on hygiene findings")
    parser.add_argument("--before", type=Path, help="original file; not checked for delivery hygiene")
    parser.add_argument("--after", type=Path, help="edited file; checked for delivery hygiene")
    parser.add_argument("--cosmetic", action="store_true", help="require unchanged visible text for a comparison")
    parser.add_argument("--tsv", type=Path, help="advisory numeric/panel membership in a Convey figure TSV")
    parser.add_argument("--json", action="store_true", help="emit one JSON object instead of a text report")

    def read(path: Path) -> tuple[str, bool]:
        return path.read_text(encoding="utf-8-sig"), path.suffix.lower() in {".tex", ".latex"}

    try:
        args = parser.parse_intermixed_args(argv)
        if (args.before is None) != (args.after is None):
            parser.error("--before and --after must be provided together")
        if args.cosmetic and args.before is None:
            parser.error("--cosmetic requires --before and --after")
        if args.files and args.before is not None:
            parser.error("use either delivered file arguments or --before/--after")
        paths = args.files if args.after is None else [args.after]
        if not paths:
            parser.error("provide a delivered file or --before and --after")
        sources = [(str(path), *read(path)) for path in paths]
        findings = [asdict(finding) for file, text, latex in sources
                    for finding in check_hygiene(text, file=file, mode=args.mode, latex=latex)]
        report = {"files": [file for file, _, _ in sources], "mode": args.mode,
                  "advisory_only": args.advisory_only, "findings": findings}
        failed = bool(findings) and not args.advisory_only
        if args.before is not None:
            before, before_latex = read(args.before)
            file, after, after_latex = sources[0]
            formats = {"before_latex": before_latex, "after_latex": after_latex}
            if args.cosmetic:
                diff = cosmetic_diff(before, after, before_name=str(args.before), after_name=file, **formats)
                report["cosmetic"] = {"unchanged": not diff, "diff": diff, "scope": COSMETIC_NOTE,
                                      "message": "visible text changed" if diff else "visible text unchanged"}
                failed = failed or bool(diff)
            else:
                report["inventory"] = inventory_diff(before, after, **formats)
        if args.tsv is not None:
            rows = _read_tsv(args.tsv)
            report["tsv"] = [{"file": file, **tsv_cross_check(text, rows, latex=latex)}
                             for file, text, latex in sources]
    except (_UsageError, OSError, UnicodeError, ValueError, csv.Error, InvalidOperation) as error:
        if "--json" in argv:
            print(json.dumps({"status": "error", "error": str(error)}, ensure_ascii=False))
        else:
            print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return 2
    report["status"] = "fail" if failed else "pass"
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        _print_report(report)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
