"""Exercise the installer CLI with isolated checkout, home, and discovery roots."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


INSTALLER = Path(__file__).resolve().parents[1] / "install.py"
FIGURE = "convey-figure"
ILLUSTRATION = "convey-illustration"
MARKER = ".convey-managed"


def mock_checkout(root):
    root.mkdir()
    script = root / "install.py"
    shutil.copy2(INSTALLER, script)
    for skill in (FIGURE, ILLUSTRATION):
        source = root / "skills" / skill
        (source / "assets").mkdir(parents=True)
        (source / "assets/info.txt").write_text(skill + " data\n", encoding="utf-8")
        (source / "SKILL.md").write_text(
            f"---\nname: {skill}\ndescription: >-\n  Real skill: folded over\n"
            "  two lines. Not for manuscripts.\n---\n\n# Skill\n",
            encoding="utf-8",
        )
    (root / "skills/convey-incomplete").mkdir()
    (root / "skills/not-convey").mkdir()
    shutil.copyfile(root / "skills" / FIGURE / "SKILL.md", root / "skills/not-convey/SKILL.md")
    return script


@pytest.fixture
def checkout(tmp_path):
    return mock_checkout(tmp_path / "checkout A")


def invoke(script, home, *args, code=0, path="", extra_env=None):
    result = subprocess.run(
        [sys.executable, "-I", "-S", str(script), *map(str, args)],
        cwd=home.parent,
        env={"HOME": str(home), "PATH": path, "GIT_CONFIG_NOSYSTEM": "1", **(extra_env or {})},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == code, result.stdout + result.stderr
    return result


@pytest.mark.parametrize("mode", ["--link", "--copy"])
def test_dry_run_plans_without_writes(checkout, tmp_path, mode):
    home, custom = tmp_path / "home", tmp_path / "custom root"
    result = invoke(checkout, home, mode, "--target", "agents", "--dir", custom, "--dry-run", "--only", FIGURE)
    source = checkout.parent / "skills" / FIGURE
    for root in (home / ".agents/skills", custom):
        entry = root / FIGURE
        assert f"mkdir {root}" in result.stdout
        if mode == "--copy":
            assert f"copy {source} -> {entry} (write {entry / MARKER})" in result.stdout
        else:
            assert f"link {entry} -> {source}" in result.stdout
    assert ILLUSTRATION not in result.stdout
    assert not home.exists()
    assert not custom.exists()
    assert not (source / MARKER).exists()


def test_repeatable_targets_install_and_check_both_roots(checkout, tmp_path):
    home = tmp_path / "home"
    targets = ("--target", "agents", "--target", "claude")
    invoke(checkout, home, *targets)
    agents, claude = home / ".agents/skills", home / ".claude/skills"
    for root in (agents, claude):
        assert {path.name for path in root.iterdir()} == {FIGURE, ILLUSTRATION}
    checked = invoke(checkout, home, *targets, "--check")
    for root in (agents, claude):
        for skill in (FIGURE, ILLUSTRATION):
            assert f"ok {root / skill} -> {checkout.parent / 'skills' / skill}" in checked.stdout
    assert not (home / ".gemini").exists()

    (agents / FIGURE).unlink()
    (claude / ILLUSTRATION).unlink()
    failed_check = invoke(checkout, home, *targets, "--check", code=1)
    assert str(agents / FIGURE) in failed_check.stderr
    assert str(claude / ILLUSTRATION) in failed_check.stderr
    assert f"ok {agents / ILLUSTRATION}" in failed_check.stdout
    assert f"ok {claude / FIGURE}" in failed_check.stdout


def test_all_expands_in_order_and_deduplicates_roots(checkout, tmp_path):
    home = tmp_path / "alternate home"
    env_home = tmp_path / "env home"
    agents, claude, gemini = (home / target for target in (".agents/skills", ".claude/skills", ".gemini/config/skills"))
    alias = tmp_path / "gemini alias"
    alias.symlink_to(gemini, target_is_directory=True)
    result = invoke(checkout, env_home, "--home", home, "--target", "claude", "--target", "all",
                    "--target", "agents", "--dir", "~//.agents/skills", "--dir", alias,
                    "--only", FIGURE, "--dry-run")
    links = [line for line in result.stdout.splitlines() if line.startswith("link ")]
    source = checkout.parent / "skills" / FIGURE
    assert links == [f"link {root / FIGURE} -> {source}" for root in (claude, agents, gemini)]
    assert not env_home.exists()
    assert not home.exists()


def test_custom_dirs_and_only_without_implicit_preset(checkout, tmp_path):
    home = tmp_path / "home"
    options = ("--dir", "~/mine", "--dir", "other", "--only", ILLUSTRATION, "--only", FIGURE,
               "--only", ILLUSTRATION)
    result = invoke(checkout, home, *options)
    entries = [line.split(" -> ", 1)[0] for line in result.stdout.splitlines() if line.startswith("link ")]
    assert entries == [f"link {root / skill}" for root in (home / "mine", tmp_path / "other")
                       for skill in (ILLUSTRATION, FIGURE)]
    assert not (home / ".agents").exists()
    invoke(checkout, home, *options, "--check")


def test_invocation_through_symlink_uses_resolved_checkout(checkout, tmp_path):
    launcher = tmp_path / "launch-installer.py"
    launcher.symlink_to(checkout)
    home = tmp_path / "home"
    invoke(launcher, home, "--only", FIGURE)
    assert (home / ".agents/skills" / FIGURE).readlink() == checkout.resolve().parent / "skills" / FIGURE
    assert not (home / ".agents/skills" / ILLUSTRATION).exists()


def test_link_lifecycle_preserves_unrelated_entries(checkout, tmp_path):
    home = tmp_path / "home"
    root = home / ".agents/skills"
    unrelated = root / "another-skill"
    unrelated.mkdir(parents=True)
    sibling = unrelated / "SKILL.md"
    sibling.write_text("unrelated payload", encoding="utf-8")
    invoke(checkout, home, "--link")
    entry = root / FIGURE
    original = entry.lstat()
    assert entry.is_symlink()
    assert entry.resolve() == checkout.parent / "skills" / FIGURE
    repeat = invoke(checkout, home, "--link")
    assert f"keep {entry}" in repeat.stdout
    assert entry.lstat() == original
    invoke(checkout, home, "--check")
    dry_run = invoke(checkout, home, "--uninstall", "--dry-run")
    assert f"unlink {entry}" in dry_run.stdout
    assert entry.is_symlink()
    invoke(checkout, home, "--uninstall")
    invoke(checkout, home, "--uninstall")  # Absent entries are already uninstalled.
    assert list(root.iterdir()) == [unrelated]
    assert sibling.read_text(encoding="utf-8") == "unrelated payload"
    assert (checkout.parent / "skills" / FIGURE / "SKILL.md").is_file()


def test_copy_lifecycle_requires_invoking_checkout_ownership(checkout, tmp_path):
    other = mock_checkout(tmp_path / "checkout B")
    home = tmp_path / "home"
    entry = home / ".agents/skills" / FIGURE
    selected = ("--only", FIGURE)
    invoke(checkout, home, *selected, "--copy")
    assert entry.is_dir() and not entry.is_symlink()
    assert (entry / "assets/info.txt").read_text(encoding="utf-8") == FIGURE + " data\n"
    marker = entry / MARKER
    marker_text = marker.read_text(encoding="utf-8")
    assert json.loads(marker_text) == {
        "source_repo": str(checkout.parent.resolve()), "skill": FIGURE, "mode": "copy",
    }  # CLI runs with an empty PATH unless a test explicitly provides Git.
    user_note = entry / "notes.txt"
    user_note.write_text("keep on repeated install", encoding="utf-8")
    repeat = invoke(checkout, home, *selected, "--copy")
    assert f"keep {entry}" in repeat.stdout
    assert user_note.is_file()
    assert f"ok {entry} -> {entry}" in invoke(checkout, home, *selected, "--check").stdout
    rejected = invoke(other, home, *selected, "--uninstall", code=1)
    assert "ownership mismatch" in rejected.stderr
    assert str(entry) in rejected.stderr
    assert marker.read_text(encoding="utf-8") == marker_text
    assert user_note.is_file()
    invoke(checkout, home, *selected, "--uninstall")
    assert not entry.exists()
    assert (checkout.parent / "skills" / FIGURE / "SKILL.md").is_file()


def test_copy_records_commit_when_git_is_available(checkout, tmp_path):
    git = shutil.which("git")
    if git is None:
        pytest.skip("Git is not installed")
    home = tmp_path / "home"
    home.mkdir()
    path = os.environ["PATH"]
    env = {"HOME": str(home), "PATH": path, "GIT_CONFIG_NOSYSTEM": "1"}

    def git_run(*args):
        return subprocess.run([git, "-C", str(checkout.parent), *args], env=env,
                              check=True, capture_output=True, text=True, timeout=10).stdout.strip()

    git_run("init", "--template=")
    git_run("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--allow-empty", "-qm", "Fixture commit")
    invoke(checkout, home, "--copy", "--only", FIGURE, path=path,
           extra_env={"GIT_DIR": str(tmp_path / "unrelated.git")})
    marker = home / ".agents/skills" / FIGURE / MARKER
    assert json.loads(marker.read_text(encoding="utf-8"))["commit"] == git_run("rev-parse", "HEAD")


@pytest.mark.parametrize("kind", ["directory", "file", "symlink", "dangling symlink"])
@pytest.mark.parametrize("mode", ["--link", "--copy", "--uninstall"])
def test_refuses_foreign_entry_before_changes(checkout, tmp_path, kind, mode):
    home = tmp_path / "home"
    entry = home / ".claude/skills" / FIGURE
    entry.parent.mkdir(parents=True)
    other = mock_checkout(tmp_path / "foreign checkout")
    payload = other.parent / "skills" / FIGURE
    if kind == "directory":
        entry.mkdir()
        (entry / "foreign.txt").write_text("keep this", encoding="utf-8")
    elif kind == "file":
        entry.write_text("keep this", encoding="utf-8")
    else:
        entry.symlink_to(payload if kind == "symlink" else tmp_path / "missing")
    before = entry.lstat()
    result = invoke(checkout, home, "--target", "agents", "--target", "claude", mode, code=1)
    assert "ownership mismatch" in result.stderr
    assert str(entry) in result.stderr
    assert entry.lstat() == before
    if kind == "directory":
        assert (entry / "foreign.txt").read_text(encoding="utf-8") == "keep this"
    if kind == "file":
        assert entry.read_text(encoding="utf-8") == "keep this"
    assert (payload / "SKILL.md").is_file()
    assert not (home / ".agents").exists()
    assert list(entry.parent.iterdir()) == [entry]


def test_uninstall_refuses_copy_marker_for_wrong_skill_or_untrusted_marker(checkout, tmp_path):
    home = tmp_path / "home"
    entry = home / ".agents/skills" / FIGURE
    entry.mkdir(parents=True)
    marker = entry / MARKER
    data = {"source_repo": str(checkout.parent), "mode": "copy", "skill": ILLUSTRATION}
    marker.write_text(json.dumps(data), encoding="utf-8")
    invoke(checkout, home, "--uninstall", "--only", FIGURE, code=1)
    assert json.loads(marker.read_text(encoding="utf-8")) == data

    marker.write_text("{broken", encoding="utf-8")
    invoke(checkout, home, "--uninstall", "--only", FIGURE, code=1)
    assert marker.read_text(encoding="utf-8") == "{broken"

    marker.rename(tmp_path / "elsewhere.json")
    external = tmp_path / "elsewhere.json"
    external.write_text(json.dumps({**data, "skill": FIGURE}), encoding="utf-8")
    marker.symlink_to(external)
    invoke(checkout, home, "--uninstall", "--only", FIGURE, code=1)
    assert marker.is_symlink() and external.is_file()


def test_uninstall_refuses_link_to_a_different_skill_in_the_same_checkout(checkout, tmp_path):
    home = tmp_path / "home"
    entry = home / ".agents/skills" / FIGURE
    entry.parent.mkdir(parents=True)
    entry.symlink_to(checkout.parent / "skills" / ILLUSTRATION)
    invoke(checkout, home, "--uninstall", "--only", FIGURE, code=1)
    assert entry.is_symlink()


def test_check_detects_broken_symlink(checkout, tmp_path):
    home = tmp_path / "home"
    entry = home / ".agents/skills" / FIGURE
    entry.parent.mkdir(parents=True)
    entry.symlink_to(tmp_path / "missing source")
    result = invoke(checkout, home, "--check", "--only", FIGURE, code=1)
    assert str(entry) in result.stderr
    assert "broken skill" in result.stderr
    assert entry.is_symlink()


@pytest.mark.parametrize("body, diagnostic", [
    (None, "missing SKILL.md"),
    ("# No YAML\n", "missing YAML frontmatter"),
    ("---\nname: convey-figure\ndescription: text\n", "unterminated YAML frontmatter"),
    ("---\nname: other\ndescription: text\n---\n", "YAML name must be convey-figure"),
    ("---\nname: convey-figure\n---\n", "YAML description must be a nonempty string"),
    ("---\nname: convey-figure\ndescription: # just a comment\n---\n", "nonempty string"),
    ("---\nname: convey-figure\ndescription: [one, two]\n---\n", "invalid YAML description"),
    ("---\nname: convey-figure\ndescription: false\n---\n", "invalid YAML description"),
    ("---\nname: convey-figure\ndescription: broken: unquoted colon\n---\n", "invalid YAML description"),
    ("---\nname: convey-figure\ndescription: 'unterminated\n---\n", "invalid YAML description"),
    ("---\nname: convey-figure\ndescription: text\ndescription: duplicate\n---\n", "duplicate YAML key"),
])
def test_check_rejects_invalid_frontmatter(checkout, tmp_path, body, diagnostic):
    home = tmp_path / "home"
    entry = home / ".agents/skills" / FIGURE
    entry.mkdir(parents=True)
    if body is not None:
        (entry / "SKILL.md").write_text(body, encoding="utf-8")
    result = invoke(checkout, home, "--check", "--only", FIGURE, code=1)
    assert str(entry) in result.stderr
    assert diagnostic in result.stderr


@pytest.mark.parametrize("description", [
    "Plain skill description. Not for review. # a comment",
    '"Style: soft blue #123456." # a comment',
    "'A skill''s description.'",
    "|2-\n  # literal body text",
    ">-\n  folded body text\n  on two lines",
    "|\n    literal text\n  # trailing comment",
])
def test_check_accepts_common_yaml_string_forms(checkout, tmp_path, description):
    (checkout.parent / "skills" / FIGURE / "SKILL.md").write_text(
        f"---\nname: '{FIGURE}'\ndescription: {description}\nmetadata:\n  version: 1\n---\n",
        encoding="utf-8",
    )
    home = tmp_path / "home"
    invoke(checkout, home, "--only", FIGURE)
    invoke(checkout, home, "--check", "--only", FIGURE)


def test_unknown_only_fails_before_writing(checkout, tmp_path):
    home = tmp_path / "home"
    result = invoke(checkout, home, "--only", FIGURE, "--only", "../unknown", code=1)
    assert "unknown skill(s): ../unknown" in result.stderr
    assert not home.exists()


def test_refuses_target_inside_source_or_another_destination(checkout, tmp_path):
    home = tmp_path / "home"
    source_nested = checkout.parent / "skills" / FIGURE / "nested"
    result = invoke(checkout, home, "--copy", "--dir", source_nested, code=1)
    assert "overlaps the checkout's source skills" in result.stderr
    assert not source_nested.exists()
    nested = home / ".agents/skills" / FIGURE / "nested"
    result = invoke(checkout, home, "--target", "agents", "--dir", nested, code=1)
    assert "overlaps the checkout or another target root" in result.stderr
    assert not home.exists()


def test_respects_existing_path_aliases_on_case_insensitive_volume(checkout, tmp_path):
    home = tmp_path / "home"
    root = tmp_path / "Custom"
    root.mkdir()
    alias = tmp_path / "custom"
    if not alias.exists():
        pytest.skip("fixture filesystem is case-sensitive")
    result = invoke(checkout, home, "--dir", root, "--dir", alias, "--only", FIGURE)
    assert result.stdout.splitlines() == [f"link {root / FIGURE} -> {checkout.parent / 'skills' / FIGURE}"]
    nested = checkout.parent / "SKILLS" / FIGURE.upper() / "nested"
    result = invoke(checkout, home, "--dir", nested, "--copy", "--only", FIGURE, code=1)
    assert "overlaps the checkout's source skills" in result.stderr
    assert not nested.exists()


def test_script_is_executable_and_standalone():
    source = INSTALLER.read_text(encoding="utf-8")
    assert source.startswith("#!/usr/bin/env python3\n")
    assert os.access(INSTALLER, os.X_OK)
    assert "brood-lord" not in source.casefold()
