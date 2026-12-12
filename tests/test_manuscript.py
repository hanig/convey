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


def test_rebuttal_template_has_only_deliverable_fields():
    text = REFERENCE.read_text(encoding="utf-8")
    before, heading, rest = text.partition("\n## Point-by-point rebuttal\n")
    assert heading, "missing rebuttal template section"
    assert before.rstrip().split("\n## ")[-1].casefold().startswith("preparatory triage")
    template = rest.split("\n## ", 1)[0].strip()
    assert "triage" not in template.casefold()
    fence = re.fullmatch(r"```(?:md|markdown)\n(.*?)\n```", template, re.DOTALL)
    assert fence, "rebuttal template must be a separate copyable block"
    quote, response, location = [line for line in fence[1].splitlines() if line.strip()]
    assert quote.startswith("> ")
    assert re.match(r"(?:- )?\*\*Response:\*\*", response)
    assert re.match(r"(?:- )?\*\*Location:\*\*", location)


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
    voice = section(GUIDE, "Voice composition")
    assert re.search(r"\bdiscover\w*\b", voice) and {"my-writing-style", "humanize"} <= set(voice.split())
    assert re.search(r"\bconvey-manuscript\b[^.;]*\bargument\b[^.;]*\bevidence\b", voice)
    assert re.search(r"\bpersonal skills?\b[^.;]*\b(?:own|handle|control)\s+voice\b", voice)
    assert "neutral" in voice and "fallback" in voice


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
