"""Regression checks for the standalone manuscript skill."""

import re

import pytest

from test_contracts import ROOT, canonical_stance, validate_skill


SKILL = ROOT / "skills/convey-manuscript"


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
