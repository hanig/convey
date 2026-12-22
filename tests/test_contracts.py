"""Portable-skill lint and regression fixtures; no host installation needed."""

import ast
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
# Owner-approved, consolidated v1.6 Nature-grade figure rulebook replacement.
SKILL_MARKDOWN_BYTE_BUDGET = 73_472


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
    directories = {path.name: path for path in skills.iterdir() if path.is_dir() or path.is_symlink()}
    assert directories.keys() == SKILL_NAMES
    for skill in directories.values():
        validate_skill(skill, stance)


def test_skill_script_inventory():
    skills = ROOT / "skills"
    scripts = {
        path.relative_to(skills).as_posix()
        for path in skills.glob("*/scripts/**/*")
        if path.is_file() and "__pycache__" not in path.parts
    }
    assert scripts == {
        "convey-figure/scripts/arc_style.py",
        "convey-figure/scripts/export_figure.py",
        "convey-manuscript/scripts/verify_manuscript.py",
    }


def test_arc_palette_hex_literals_stay_in_sync():
    hex_color = re.compile(r"#[0-9a-f]{6}\b", re.IGNORECASE)
    figure = ROOT / "skills/convey-figure"
    contracts = (ROOT / "docs/contracts.md").read_text(encoding="utf-8")
    canonical = {color.upper() for color in hex_color.findall(contracts)}
    palette = ast.parse((figure / "scripts/arc_style.py").read_text(encoding="utf-8"))
    names = {"ARC_PALETTE", "ARC_PASTELS", "ARC_SEQUENTIAL_TEAL_NAVY", "NATURE_PALETTE"}
    assignments = {
        target.id: statement.value
        for statement in palette.body if isinstance(statement, ast.Assign)
        for target in statement.targets if isinstance(target, ast.Name)
    }
    values = [assignments[name] for name in sorted(names)]
    # NATURE_PALETTE uses named module-level swatches rather than inline literals.
    swatches = {node.id for value in values for node in ast.walk(value) if isinstance(node, ast.Name)}
    values.extend(assignments[name] for name in sorted(swatches))
    code_colors = {
        node.value.upper() for value in values for node in ast.walk(value)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
        and hex_color.fullmatch(node.value)
    }
    assert code_colors <= canonical, f"Palette colors missing from docs/contracts.md: {sorted(code_colors - canonical)}"
    for path in (figure / "references/arc-style.md", figure / "SKILL.md"):
        colors = {color.upper() for color in hex_color.findall(path.read_text(encoding="utf-8"))}
        assert colors <= canonical, f"{path}: missing from docs/contracts.md: {sorted(colors - canonical)}"
        assert colors <= code_colors, f"{path}: missing from arc_style.py: {sorted(colors - code_colors)}"


def test_skill_markdown_stays_within_byte_budget():
    total = sum(path.stat().st_size for path in (ROOT / "skills").rglob("*.md") if path.is_file())
    assert total <= SKILL_MARKDOWN_BYTE_BUDGET, (
        f"Skill Markdown uses {total:,} bytes; v1.6 ceiling is {SKILL_MARKDOWN_BYTE_BUDGET:,}"
    )


def skill_section(skill: str, heading: str) -> str:
    path = ROOT / "skills" / skill / "SKILL.md"
    text = path.read_text(encoding="utf-8")
    _, match, rest = text.partition(f"\n## {heading}\n")
    assert match, f"{path}: missing {heading} section"
    section, _, _ = rest.partition("\n## ")
    return " ".join(section.replace("*", "").replace("`", "").casefold().split())


@pytest.mark.parametrize("skill", sorted(SKILL_NAMES))
def test_precedence_and_preservation_gate(skill):
    text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## (.+)$", text, re.MULTILINE)
    assert headings[headings.index("Stance") + 1] == "Precedence and preservation"
    gate = skill_section(skill, "Precedence and preservation")
    precedence, preservation = gate.split(" - ", 1)
    user, inherited, defaults = precedence.split(">")
    assert re.search(r"\buser\b", user)
    assert re.search(r"\b(?:host|series|venue)\b", inherited)
    assert re.search(r"\b(?:defaults?|fallback)\b", defaults)
    assert re.search(r"\b(?:freeze|preserve|unchanged)\b", preservation)
    assert re.search(r"\b(?:wording|text|prose)\b", preservation)
    assert re.search(r"\b(?:unless|authorized)\b", preservation)


@pytest.mark.parametrize("skill", ["convey-manuscript", "convey-interactive"])
def test_cosmetic_pass_verifies_visible_text(skill):
    gate = skill_section(skill, "Precedence and preservation")
    assert "cosmetic" in gate and "visible text" in gate
    assert re.search(r"\b(?:diff|compare|verify|check)\b", gate)
    assert re.search(r"\b(?:unchanged|revert|unauthorized)\b", gate)


@pytest.mark.parametrize("skill", ["convey-figure", "convey-illustration"])
def test_opt_in_variant_picker(skill):
    picker = skill_section(skill, "Variants / picker mode")
    assert re.search(r"\b(?:opt-in|only when asked|on request)\b", picker)
    assert re.search(r"3\s*[–-]\s*4", picker) and re.search(r"\b(?:id|identifier)\b", picker)
    assert re.search(r"\b(?:freeze|frozen)\b", picker)
    assert re.search(r"\b(?:one|single|shared) spec\w*\b", picker)
    assert re.search(r"\b(?:re[- ]?check|verify|compare)\b", picker)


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
