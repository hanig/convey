"""Portable-skill lint and regression fixtures; no host installation needed."""

import re
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SKILL_NAMES = {
    "convey-figure", "convey-illustration", "convey-interactive", "convey-manuscript",
}
BOUNDARY = re.compile(
    r"\b(?:(?:not for|not intended for|do not use for)\s+\w"
    r"|use convey-(?:figure|illustration|interactive|manuscript) instead\b|out of scope\b)",
    re.IGNORECASE,
)
PARENT_PATH = re.compile(r"(?<![\w.])\.\.[/\\]")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
STANCE = "## Stance"


def stance_locations(lines: list[str]) -> list[int]:
    locations = []
    open_fence = ""
    for i, line in enumerate(lines):
        if match := FENCE.match(line):
            marker, info = match.groups()
            if not open_fence:
                open_fence = marker
            elif marker.startswith(open_fence) and not info.strip():
                open_fence = ""
        elif not open_fence and line == STANCE:
            locations.append(i)
    return locations


def canonical_stance(contracts: Path) -> list[str]:
    lines = contracts.read_text(encoding="utf-8").splitlines()
    locations = stance_locations(lines)
    assert len(locations) == 1, f"{contracts}: expected one Stance heading"
    start, = locations
    block = lines[start:start + 6]
    assert len(block) == 6 and all(line.startswith("- ") for line in block[1:]), (
        f"{contracts}: expected five canonical Stance lines"
    )
    assert lines[start + 6:start + 7] in ([], [""]), f"{contracts}: extra Stance text"
    return block


def validate_skill(skill: Path, stance: list[str]) -> None:
    assert skill.name in SKILL_NAMES, f"{skill}: unknown skill directory name"
    assert not skill.is_symlink(), f"{skill}: skill directory is a symlink"
    skill_root = skill.resolve()
    for path in sorted(skill.rglob("*")):
        assert path.resolve().is_relative_to(skill_root), f"{path}: leaves the skill directory"
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            # Binary assets are not text references; their paths are still checked.
            continue
        assert not PARENT_PATH.search(text), f"{path}: parent-directory reference"
        assert "brood-lord" not in text.casefold(), f"{path}: mentions brood-lord"

    skill_md = skill / "SKILL.md"
    assert skill_md.is_file(), f"{skill}: missing SKILL.md"
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    assert lines and lines[0] == "---" and "---" in lines[1:], (
        f"{skill_md}: missing YAML frontmatter"
    )
    end = lines.index("---", 1)
    frontmatter = yaml.safe_load("\n".join(lines[1:end]))
    assert isinstance(frontmatter, dict), f"{skill_md}: frontmatter must be a mapping"
    assert frontmatter.get("name") == skill.name, f"{skill_md}: YAML name must match directory"
    description = frontmatter.get("description")
    assert isinstance(description, str) and BOUNDARY.search(" ".join(description.split())), (
        f"{skill_md}: YAML description must give boundary guidance (e.g., 'Not for …')"
    )

    body = lines[end + 1:]
    locations = stance_locations(body)
    assert len(locations) == 1, f"{skill_md}: expected one Stance heading"
    start, = locations
    stop = start + len(stance)
    assert body[start:stop] == stance and body[stop:stop + 1] in ([], [""]), (
        f"{skill_md}: Stance must match docs/contracts.md verbatim"
    )


def test_repository_skills_follow_contract():
    stance = canonical_stance(ROOT / "docs/contracts.md")
    skills = ROOT / "skills"
    if not skills.exists():
        pytest.skip("foundation checkout: no skill directories yet")
    for skill in sorted(skills.iterdir()):
        if skill.is_dir() or skill.is_symlink():
            validate_skill(skill, stance)


@pytest.fixture
def skill_fixture(tmp_path):
    skill = tmp_path / "skills" / "convey-figure"
    (skill / "references").mkdir(parents=True)
    stance = canonical_stance(ROOT / "docs/contracts.md")
    (skill / "SKILL.md").write_text(
        "---\nname: convey-figure\ndescription: >-\n"
        "  Compose and export static data figures. Not for interactive HTML;\n"
        "  use convey-interactive instead.\n---\n\n"
        + "\n".join(stance)
        + "\n\nSee [style](references/style.md).\n",
        encoding="utf-8",
    )
    (skill / "references/style.md").write_text("Use a clear hierarchy.\n", encoding="utf-8")
    return skill, stance


def test_accepts_standalone_skill(skill_fixture):
    validate_skill(*skill_fixture)


@pytest.mark.parametrize(
    ("relative_path", "old", "new", "diagnostic"),
    [
        ("SKILL.md", "name: convey-figure", "name: convey-interactive", "YAML name"),
        ("SKILL.md", "description:", "summary:", "boundary guidance"),
        ("SKILL.md", " Not for interactive HTML;\n  use convey-interactive instead.", "",
         "boundary guidance"),
        ("SKILL.md", "- Small edits stay small.", "- Redesign even small edits.", "Stance"),
        ("references/style.md", "Use a clear hierarchy.", "[Global config](../../config.md)",
         "parent-directory reference"),
        ("references/style.md", "Use a clear hierarchy.", "Integrates with Brood-Lord.",
         "mentions brood-lord"),
    ],
    ids=["wrong-name", "missing-description", "no-boundary", "mutated-stance",
         "parent-path", "external-dependency"],
)
def test_rejects_broken_skill(skill_fixture, relative_path, old, new, diagnostic):
    skill, stance = skill_fixture
    path = skill / relative_path
    text = path.read_text(encoding="utf-8")
    assert old in text, "mutation must change this fixture"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(AssertionError, match=diagnostic):
        validate_skill(skill, stance)


def test_rejects_stance_only_in_code_example(skill_fixture):
    skill, stance = skill_fixture
    path = skill / "SKILL.md"
    text = path.read_text(encoding="utf-8")
    block = "\n".join(stance)
    path.write_text(text.replace(block, f"```md\n{block}\n```"), encoding="utf-8")
    with pytest.raises(AssertionError, match="Stance heading"):
        validate_skill(skill, stance)


def test_rejects_symlink_to_external_asset(skill_fixture, tmp_path):
    skill, stance = skill_fixture
    outside = tmp_path / "outside.md"
    outside.write_text("Unbundled assets don't ship with a skill.\n", encoding="utf-8")
    (skill / "references/outside.md").symlink_to(outside)
    with pytest.raises(AssertionError, match="leaves the skill directory"):
        validate_skill(skill, stance)
