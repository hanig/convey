"""Local, read-only overlap guard; not a privacy proof.

Scan working copies (including untracked files), not Git history. Match exact
10-word windows after case, Unicode, punctuation and whitespace normalization.
No coverage for paraphrases, rasterized text, or text a PDF parser cannot recover.
The real scan never writes source text or shingles, and reports only counts and
paths (no excerpts). Fixtures below write only synthetic material to tmp_path.
"""

import codecs
import os
import re
import unicodedata
from pathlib import Path

import pymupdf
import pytest


ROOT = Path(__file__).resolve().parents[1]
HOST_SKILL_DIRS = (
    ".agents/skills", ".claude/skills", ".gemini/config/skills",
    ".codex/skills", ".cursor/skills", ".lor/skills",
)
PRIVATE_SKILLS = ("humanize", "my-writing-style")
TEXT_DIRS = ("skills", "docs", "eval", "examples")
PDF_DIRS = {"eval", "examples"}
WORD = re.compile(r"[^\W_]+")
WINDOW = 10


def _walk_error(error: OSError) -> None:
    pytest.fail(f"Cannot enumerate files: {error.filename}", pytrace=False)


def _files(root: Path, *, follow_links: bool = False):
    if not root.is_dir() or (root.is_symlink() and not follow_links):
        return
    visited = set()
    for directory, subdirs, filenames in os.walk(root, followlinks=follow_links, onerror=_walk_error):
        directory = Path(directory)
        if follow_links:
            resolved = directory.resolve()
            if resolved in visited:
                subdirs.clear()
                continue
            visited.add(resolved)
        for filename in filenames:
            path = directory / filename
            if (follow_links or not path.is_symlink()) and path.is_file():
                yield path


def _local_sources(home: Path) -> list[Path]:
    # Installed personal skills and their references may themselves be symlinks.
    return sorted({
        path.resolve()
        for directory in HOST_SKILL_DIRS
        for skill in PRIVATE_SKILLS
        for path in _files(home / directory / skill, follow_links=True)
    })


def _plain_text(path: Path) -> str | None:
    try:
        data = path.read_bytes()
    except OSError:
        pytest.fail(f"Cannot read file: {path}", pytrace=False)
    encoding = "utf-8-sig"
    if data.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        encoding = "utf-32"
    elif data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encoding = "utf-16"
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError:
        return None
    return None if "\0" in text else text


def _pdf_text(path: Path) -> str:
    # Native diagnostics from a broken PDF need not be safe to print.
    tools = pymupdf.TOOLS
    errors = tools.mupdf_display_errors()
    warnings = tools.mupdf_display_warnings()
    tools.mupdf_display_errors(False)
    tools.mupdf_display_warnings(False)
    try:
        with pymupdf.open(path) as pdf:
            flags = pymupdf.TEXTFLAGS_TEXT | pymupdf.TEXT_DEHYPHENATE
            return "\n".join(page.get_text("text", flags=flags) for page in pdf)
    except (OSError, ValueError, RuntimeError):
        pytest.fail(f"Cannot extract PDF text: {path}", pytrace=False)
    finally:
        tools.reset_mupdf_warnings()
        tools.mupdf_display_errors(errors)
        tools.mupdf_display_warnings(warnings)


def _shingles(text: str) -> set[tuple[str, ...]]:
    words = WORD.findall(unicodedata.normalize("NFKC", text).casefold())
    return {tuple(words[start:start + WINDOW]) for start in range(len(words) - WINDOW + 1)}


def _workspace_files(repo: Path):
    readme = repo / "README.md"
    if not readme.is_symlink() and readme.is_file():
        yield readme, False
    # Scan actual files, without following repository symlinks off the checkout.
    for directory in TEXT_DIRS:
        for path in _files(repo / directory):
            yield path, directory in PDF_DIRS and path.suffix.casefold() == ".pdf"


def _check_no_private_leak(home: Path, repo: Path) -> None:
    source_count = 0
    private = set()
    for path in _local_sources(home):
        text = _plain_text(path)
        if text is not None:
            source_count += 1
            private.update(_shingles(text))
    if not source_count:
        pytest.skip("Local privacy scan: no personal skill text files found in standard host locations")

    target_count = 0
    overlaps = {}
    for path, is_pdf in _workspace_files(repo):
        text = _pdf_text(path) if is_pdf else _plain_text(path)
        if text is not None:
            target_count += 1
            matches = len(private.intersection(_shingles(text)))
            if matches:
                overlaps[path.relative_to(repo)] = matches

    print(f"Privacy scan: {source_count} source files, {target_count} workspace files, "
          f"{len(overlaps)} files with overlap")
    if overlaps:
        # Avoid assertion introspection or tracebacks exposing any local variables.
        pytest.fail("\n".join(f"{path}: {n} matching shingles" for path, n in sorted(overlaps.items())),
                    pytrace=False)


def test_no_private_leak():
    _check_no_private_leak(Path.home(), ROOT)


COPIED = "Crimson lanterns illuminate six quiet harbors before drifting clouds arrive."


@pytest.fixture
def synthetic_scan(tmp_path):
    home = tmp_path / "home"
    source = home / ".agents/skills/humanize/references/sample.md"
    source.parent.mkdir(parents=True)
    source.write_text("Results are shown as the mean and standard deviation.\n\n" + COPIED,
                      encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    return home, repo


def test_skips_when_private_skills_are_absent(tmp_path):
    with pytest.raises(pytest.skip.Exception, match="no personal skill text files"):
        _check_no_private_leak(tmp_path / "no-home", tmp_path / "repo")


def test_commonplace_eight_word_overlap_does_not_fail(synthetic_scan, capsys):
    home, repo = synthetic_scan
    # The shared window has eight words: "are shown as the mean and standard deviation".
    (repo / "README.md").write_text(
        "Values are shown as the mean and standard deviation. No further results were reported.",
        encoding="utf-8",
    )
    _check_no_private_leak(home, repo)
    assert "1 source files, 1 workspace files, 0 files with overlap" in capsys.readouterr().out


@pytest.mark.parametrize("relative", ["README.md", *[f"{root}/nested/draft" for root in TEXT_DIRS]])
def test_injected_text_overlap_fails(synthetic_scan, relative):
    home, repo = synthetic_scan
    target = repo / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(COPIED.upper().replace(" ", "\n\n"), encoding="utf-8")
    with pytest.raises(pytest.fail.Exception) as failure:
        _check_no_private_leak(home, repo)
    assert str(failure.value) == f"{relative}: 1 matching shingles"


@pytest.mark.parametrize("directory", sorted(PDF_DIRS))
def test_injected_pdf_text_layer_overlap_fails(synthetic_scan, directory):
    home, repo = synthetic_scan
    target = repo / directory / "figure.pdf"
    target.parent.mkdir()
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((50, 60), COPIED)
        pdf.save(target, deflate=True)
    with pytest.raises(pytest.fail.Exception) as failure:
        _check_no_private_leak(home, repo)
    assert str(failure.value) == f"{directory}/figure.pdf: 1 matching shingles"
