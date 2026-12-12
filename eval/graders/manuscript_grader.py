"""Grade delivered manuscript hygiene and report advisory content inventories."""

from pathlib import Path

from . import INTEGRITY, UNIVERSAL, check, result, verifier


def grade_manuscript(path, *, before=None, mode="auto"):
    path = Path(path)
    tool = verifier("convey-manuscript", "verify_manuscript")
    report = result()
    integrity = report[INTEGRITY]
    scientific = report[UNIVERSAL]

    def read(file):
        return file.read_text(encoding="utf-8-sig"), file.suffix.lower() in {".tex", ".latex"}

    try:
        text, latex = read(path)
        if not text.strip() or "\0" in text:
            raise ValueError("Source is empty or contains NUL")
    except (OSError, ValueError) as exc:
        integrity["readable_source"] = check("fail", str(exc))
        return report
    integrity["readable_source"] = check("pass", path.name)
    findings = tool.check_hygiene(text, file=path.name, mode=mode, latex=latex)
    for rule in ("html_comment", "local_path", "revision_narration"):
        # Report line numbers, not leaked source text.
        lines = sorted({finding.line for finding in findings if finding.rule == rule})
        integrity[rule] = check("fail" if lines else "pass", {"lines": lines})
    scientific["inventory_summary"] = check("unverified", {
        "counts": {key: sum(values.values()) for key, values in tool.inventory(text, latex=latex).items()},
        "note": "Advisory only. An inventory cannot determine whether claims, units or uncertainty are preserved in context.",
    })
    if before is not None:
        try:
            original, original_latex = read(Path(before))
        except (OSError, ValueError) as exc:
            scientific["before_after_inventory"] = check("unverified", str(exc))
        else:
            scientific["before_after_inventory"] = check("unverified", tool.inventory_diff(
                original, text, before_latex=original_latex, after_latex=latex))
    return report
