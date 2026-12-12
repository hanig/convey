"""Regression checks for the standalone manuscript skill."""

import re
from hashlib import sha256
from pathlib import Path

import pytest

from test_contracts import ROOT, canonical_stance, validate_skill


SKILL = ROOT / "skills/convey-manuscript"
GUIDE = SKILL / "SKILL.md"
REFERENCE = SKILL / "references/fidelity-and-rebuttals.md"


def section(path: Path, heading: str) -> str:
    text = path.read_text(encoding="utf-8")
    _, marker, rest = text.partition(f"\n## {heading}\n")
    assert marker, f"{path}: missing {heading!r}"
    return " ".join(rest.partition("\n## ")[0].casefold().replace("`", "").split())


@pytest.mark.parametrize(("path", "heading"), [
    (GUIDE, "Build the argument"),
    (REFERENCE, "Verb ladder and claim consistency"),
], ids=["skill", "reference"])
def test_verb_ladder_preserves_claim_strength_and_flags_conflicts(path, heading):
    text = section(path, heading)
    for rung in (
        r"\bprove\b[^;|]*(?:\|[^|]*)?theorem",
        r"show / demonstrate / establish.*?direct evidence.*?rules out relevant alternatives",
        r"find / observe / report.*?direct empirical result",
        r"suggest / indicate / hypothesize.*?inference",
    ):
        assert re.search(rung, text)
    for term in (
        "rung and hedge level", "abstract", "introduction", "results", "captions", "conclusion",
        "conflicting claims or numbers", "silently choos", "do not weaken supported claims",
        "reviewer", "we study/explore/investigate", "finding", "documented",
    ):
        assert term in text


@pytest.mark.parametrize(("path", "heading"), [
    (GUIDE, "Build the argument"),
    (REFERENCE, "Verb ladder and claim consistency"),
], ids=["skill", "reference"])
def test_headline_comparison_and_skim_test(path, heading):
    text = section(path, heading)
    for term in (
        "claim before number", "pattern in words", "one representative headline comparison",
        "uncertainty", "table for full values", "skim test", "abstract", "headings",
        "section openings", "figure captions",
    ):
        assert term in text


@pytest.mark.parametrize(("path", "heading"), [
    (GUIDE, "Revise and respond"),
    (REFERENCE, "Cutting to a length limit"),
], ids=["skill", "reference"])
def test_length_cutting_triage_and_protections(path, heading):
    text = section(path, heading)
    triage = ("repeated points", "roadmaps", "unrelated background", "exploratory results", "sweeps")
    positions = [text.index(term) for term in triage]
    assert positions == sorted(positions)
    assert re.search(r"(?:1–3|one to three) sentences", text)
    for term in (
        "spine", "central", "supporting", "ancillary", "off-spine", "supplement",
        "nonredundant", "counterevidence", "reproduction", "standalone caption credits", "recalibrate",
    ):
        assert term in text


@pytest.mark.parametrize(("path", "heading"), [
    (GUIDE, "Revise and respond"),
    (REFERENCE, "Edit verification"),
], ids=["skill", "reference"])
def test_revision_narration_and_invariant_check(path, heading):
    text = section(path, heading)
    for term in (
        "no revision narration in manuscript prose", "in this revised version",
        "as requested by the reviewer", "rebuttal letter", "manuscript body", "authorized content or tightening edits",
        "numbers", "citation keys", "labels", "urls", "before and after", "log", "reason",
    ):
        assert term in text


@pytest.mark.parametrize(("path", "heading"), [
    (GUIDE, "Revise and respond"),
    (REFERENCE, "Edit verification"),
], ids=["skill", "reference"])
def test_fresh_reader_is_opt_in_and_quotes_the_edited_manuscript(path, heading):
    text = section(path, heading)
    for term in (
        "opt-in fresh-reader check", "full-manuscript edits", "clean reader",
        "only the edited manuscript paths", "main claim in one sentence", "verbatim quotes",
        "undefined terms", "unsupported claims", "discard", "defensive caveats",
    ):
        assert term in text
    assert re.search(r"(?:never|do not) ask .*?defensive caveats", text)


def test_camera_ready_attribution_pins_source_and_license():
    revision = "e621df78e360098cf7175b155de732a757b997fb"
    upstream = section(ROOT / "UPSTREAM.md", "alstonlo/camera-ready")
    assert f"[{revision}](https://github.com/alstonlo/camera-ready/tree/{revision})" in upstream
    assert "mit (copyright © 2026 alston lo)" in upstream
    assert "**shipped:**" in upstream and "**not adopted:**" in upstream

    notices = (ROOT / "THIRD_PARTY.md").read_text(encoding="utf-8").splitlines()
    row, = (line for line in notices if line.startswith("| `alstonlo/camera-ready`"))
    assert f"`alstonlo/camera-ready` @ `{revision}`" in row
    assert "MIT, Copyright (c) 2026 Alston Lo" in row
    assert "[MIT license](LICENSES/camera-ready-MIT.md)" in row

    reference = REFERENCE.read_text(encoding="utf-8").splitlines()
    assert "K-Dense's `scientific-writing`" in reference[-1]
    assert "`alstonlo/camera-ready`" in reference[-1] and "(MIT)" in reference[-1]

    # Exact bytes of the LICENSE at the revision above, including its final newline.
    license_text = (ROOT / "LICENSES/camera-ready-MIT.md").read_bytes()
    assert sha256(license_text).hexdigest() == (
        "bf3dc10ce4e513d4782e3ef93b56c23159368a0e1ba34f8b4964fd844fa1ebfe"
    )


def test_manuscript_follows_portable_contract():
    validate_skill(SKILL, canonical_stance(ROOT / "docs/contracts.md"))


def test_voice_composition_is_discovered_and_has_neutral_fallback():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    voice = text.split("## Voice composition\n", 1)[1]
    composed, fallback = voice.split("If neither personal skill is available", 1)
    for requirement in (
        "user's voice", "host's discovered skill list", "load", "`my-writing-style`",
        "`humanize`", "if available", "defer voice and register",
        "owns argument, evidence, and structure", "personal skills own voice",
    ):
        assert requirement in composed.casefold()
    for requirement in (
        "neutral scientific prose", "active voice", "hedging", "consistent terminology",
        "no filler", "standalone fallback", "not an imitation", "do not copy personal style rules",
    ):
        assert requirement in fallback.casefold()


def test_manuscript_has_no_hardcoded_private_paths_or_manifest_ceremony():
    for path in sorted(SKILL.rglob("*")):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        relative = path.relative_to(SKILL)
        if re.search(r"~[/\\]|/(?:Users|home)/|\$(?:\{HOME\}|HOME\b)", text):
            pytest.fail(f"{relative}: hardcoded home path", pytrace=False)
        if re.search(r"\bmanifest\w*\b|_manifest\b", text, re.IGNORECASE):
            pytest.fail(f"{relative}: manuscript work must not depend on manifests", pytrace=False)
