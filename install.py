#!/usr/bin/env python3
"""Install standalone Convey skills without changing host settings or Python packages."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


TARGETS = {
    "agents": ".agents/skills",
    "claude": ".claude/skills",
    "gemini": ".gemini/config/skills",
}
MARKER = ".convey-managed"


def target_roots(args):
    home = (args.home or Path.home()).expanduser().resolve()
    targets = args.target or ([] if args.dir else ["agents"])
    roots = [home / TARGETS[name] for target in targets
             for name in (TARGETS if target == "all" else (target,))]
    for directory in args.dir:
        if directory == "~" or directory.startswith("~/"):
            roots.append(home / directory[2:].lstrip("/"))
        else:
            roots.append(Path(directory).expanduser())
    unique = {}
    for root in roots:
        root = root.resolve()
        unique.setdefault(path_identity(root), root)
    return list(unique.values())


def path_identity(path):
    """Recognize aliases to existing paths, including on case-insensitive hosts."""
    try:
        info = path.stat()
    except (FileNotFoundError, NotADirectoryError):
        return path
    return (info.st_dev, info.st_ino)


def discover_skills(repo, only):
    skills = {skill.name: skill for skill in sorted((repo / "skills").glob("convey-*"))
              if skill.is_dir() and skill.resolve() == skill and (skill / "SKILL.md").is_file()}
    unknown = [name for name in dict.fromkeys(only) if name not in skills]
    if unknown:
        raise ValueError(f"unknown skill(s): {', '.join(unknown)}; available: {', '.join(skills) or 'none'}")
    if not skills:
        raise ValueError(f"no skills/convey-*/SKILL.md found in {repo}; use a complete Convey checkout")
    return [skills[name] for name in dict.fromkeys(only)] if only else list(skills.values())


def path_mode(path):
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return 0


def ownership(entry, source, repo):
    """Classify a destination without following it for destructive operations."""
    mode = path_mode(entry)
    if not mode:
        return "absent"
    if stat.S_ISLNK(mode):
        try:
            if entry.resolve() == source:
                return "link"
        except (OSError, RuntimeError):
            pass  # Unresolvable links provide no ownership evidence.
    if stat.S_ISDIR(mode):
        marker = entry / MARKER
        if stat.S_ISREG(path_mode(marker)):
            try:
                data = json.loads(marker.read_text(encoding="utf-8"))
            except ValueError:
                data = None
            if (isinstance(data, dict) and data.get("mode") == "copy"
                    and data.get("skill") == source.name and data.get("source_repo") == str(repo)):
                return "copy"
    return "foreign"


def guard_layout(roots, skills, repo):
    """Do not write into source trees or use an installed entry as a discovery root."""
    # Keep identities for existing ancestors: spelling checks alone are not enough
    # on a case-insensitive filesystem. Do not follow an existing destination link.
    source_id = path_identity(repo / "skills")
    protected = {prefix: path_identity(prefix)
                 for root in [*roots, repo] for prefix in (root, *root.parents)}
    protected_ids = set(protected.values())
    for root in roots:
        if any(protected[parent] == source_id for parent in (root, *root.parents)):
            raise ValueError(f"target root {root} overlaps the checkout's source skills; choose another --dir")
        for skill in skills:
            entry = root / skill.name
            if entry in protected or (stat.S_ISDIR(path_mode(entry)) and path_identity(entry) in protected_ids):
                raise ValueError(f"destination {entry} overlaps the checkout or another target root; choose another --dir")


def plan_changes(args, roots, skills, repo):
    guard_layout(roots, skills, repo)
    actions, errors = [], []
    for root in roots:
        mode = path_mode(root)
        if mode and not stat.S_ISDIR(mode):
            errors.append(f"target root {root} is not a directory; choose another --dir")
            continue
        if not mode and not args.uninstall:
            actions.append(("mkdir", root, None))
        for source in skills:
            entry = root / source.name
            owner = ownership(entry, source, repo)
            if owner == "foreign":
                errors.append(f"{entry}: ownership mismatch; not managed by {repo}. "
                              "Use its owning checkout to uninstall it, move it aside, or choose another --dir.")
            elif args.uninstall:
                actions.append(({"absent": "absent", "link": "unlink", "copy": "remove copy"}[owner],
                                entry, source))
            elif owner == "absent":
                actions.append((args.mode, entry, source))
            elif owner == args.mode:
                actions.append(("keep", entry, source))
            else:
                errors.append(f"{entry}: already installed in {owner} mode; run --uninstall with "
                              "the same target and skill, then install in the requested mode.")
    return actions, errors


def git_commit(repo):
    # Do not record another repository's HEAD when invoked from a Git hook.
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
                "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_INDEX_FILE"):
        env.pop(key, None)
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--show-toplevel", "--verify", "HEAD"],
            check=True, capture_output=True, encoding="utf-8", errors="replace", timeout=5, env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    lines = result.stdout.splitlines()
    if len(lines) == 2 and Path(lines[0]).resolve() == repo:
        return lines[1]
    return None


def install_copy(entry, source, repo, commit):
    # Reserve a new directory first; if it already exists, never copy over it.
    entry.mkdir()
    try:
        shutil.copytree(source, entry, symlinks=True, dirs_exist_ok=True)
        data = {"source_repo": str(repo), "skill": source.name, "mode": "copy"}
        if commit is not None:
            data["commit"] = commit
        with (entry / MARKER).open("x", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.write("\n")
    except Exception:
        shutil.rmtree(entry)
        raise


def apply_changes(actions, repo, dry_run):
    commit = git_commit(repo) if not dry_run and any(action == "copy" for action, _, _ in actions) else None
    for action, entry, source in actions:
        message = f"{action} {entry}"
        if action == "link":
            message += f" -> {source}"
        elif action == "copy":
            message = f"copy {source} -> {entry} (write {entry / MARKER})"
        if not dry_run:
            if action == "mkdir":
                entry.mkdir(parents=True, exist_ok=True)
            elif action == "link":
                entry.symlink_to(source, target_is_directory=True)
            elif action == "copy":
                install_copy(entry, source, repo, commit)
            elif action in ("unlink", "remove copy"):
                expected = "link" if action == "unlink" else "copy"
                if ownership(entry, source, repo) != expected:
                    raise ValueError(f"{entry}: ownership changed; rerun --uninstall to inspect the current entry")
                if action == "unlink":
                    entry.unlink()
                else:
                    shutil.rmtree(entry)
        print(message)


# The skill contract uses a YAML block mapping with scalar name/description.
# Support plain, quoted, and folded/literal values without importing a YAML package.
YAML_KEY = re.compile(r"([\w-]+|'[\w-]+'|\"[\w-]+\"):(?=\s|$)[ \t]*(.*)")
YAML_BLOCK = re.compile(r"[>|](?:[1-9][+-]?|[+-][1-9]?)?")
YAML_NON_STRING = re.compile(
    r"(?:~|null|true|false|yes|no|on|off"
    r"|[-+]?(?:0[xob][\da-f_]+|\d[\d_]*(?::[0-5]?\d)+(?:\.[\d_]*)?"
    r"|\d[\d_]*(?:\.[\d_]*)?(?:e[-+]?\d+)?|\.[\d_]+(?:e[-+]?\d+)?|\.inf|\.nan)"
    r"|\d{4}-\d{1,2}-\d{1,2}(?:[t ].*)?)", re.IGNORECASE,
)


def without_yaml_comment(line):
    return re.split(r"(?:^|\s+)#", line, maxsplit=1)[0].rstrip()


def yaml_scalar(raw, continuation):
    """Read a scalar, normalizing block whitespace (only content is checked)."""
    if raw.startswith(("'", '"')):
        if raw[0] == '"':
            value, end = json.JSONDecoder().raw_decode(raw)
        else:
            match = re.match(r"'((?:[^']|'')*)'", raw)
            if not match:
                raise ValueError("unterminated quoted string")
            value, end = match[1].replace("''", "'"), match.end()
        tail = raw[end:]
        if (tail and not re.fullmatch(r"[ \t]+(?:#.*)?", tail)) or any(
                without_yaml_comment(line.strip()) for line in continuation):
            raise ValueError("unexpected content after quoted string")
        return value

    value = without_yaml_comment(raw)
    if YAML_BLOCK.fullmatch(value):
        lines = [line for line in continuation if line.strip()]
        if not lines:
            return ""
        indent = re.search(r"[1-9]", value)
        width = int(indent[0]) if indent else len(lines[0]) - len(lines[0].lstrip(" "))
        content = []
        trailing_comment = False
        for line in lines:
            if width and not trailing_comment and line.startswith(" " * width):
                content.append(line[width:])
            elif line.lstrip(" ").startswith("#"):
                trailing_comment = True
            else:
                raise ValueError("invalid block indentation")
        return " ".join(content)
    lines = [value] + [without_yaml_comment(line.strip()) for line in continuation]
    value = " ".join(line for line in lines if line)
    if (value.startswith(tuple("[]{},&*!|>\"'%@`")) or re.search(r"(?:^[-?:] |:(?:\s|$))", value)
            or YAML_NON_STRING.fullmatch(value)):
        raise ValueError("expected a YAML string")
    return value


def check_skill(entry, name):
    resolved = entry.resolve(strict=True)
    path = resolved / "SKILL.md"
    if not path.is_file():
        raise ValueError(f"missing SKILL.md at {path}")
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if not lines or lines[0].rstrip() != "---":
        raise ValueError(f"{path}: missing YAML frontmatter")
    fields = {}
    key = None
    for line in lines[1:]:
        if line.rstrip() == "---":
            break
        if not line.strip() or line.startswith("#"):
            continue
        if line[0].isspace() and key is not None:
            fields[key][1].append(line)
            continue
        match = YAML_KEY.fullmatch(line)
        if not match:
            raise ValueError(f"{path}: expected a YAML frontmatter mapping")
        key = match[1].strip("'\"")
        if key in fields:
            raise ValueError(f"{path}: duplicate YAML key {key}")
        fields[key] = (match[2], [])
    else:
        raise ValueError(f"{path}: unterminated YAML frontmatter")
    for key in ("name", "description"):
        try:
            value = yaml_scalar(*fields.get(key, ("", [])))
        except ValueError as exc:
            raise ValueError(f"{path}: invalid YAML {key}: {exc}") from exc
        if key == "name" and value != name:
            raise ValueError(f"{path}: YAML name must be {name}")
        if not value.strip():
            raise ValueError(f"{path}: YAML {key} must be a nonempty string")
    return resolved


def check_installations(roots, skills):
    errors = []
    for root in roots:
        for skill in skills:
            entry = root / skill.name
            try:
                resolved = check_skill(entry, skill.name)
            except (OSError, ValueError, RuntimeError) as exc:
                errors.append(f"{entry}: missing or broken skill: {exc}")
            else:
                print(f"ok {entry} -> {resolved}")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Links require the checkout to stay in place. Use --copy for a standalone copy. "
               "To refresh a copy or switch modes, uninstall it first with the same checkout.",
    )
    parser.add_argument("--target", action="append", choices=[*TARGETS, "all"],
                        help="discovery root preset; repeatable (default: agents if no root is supplied)")
    parser.add_argument("--dir", action="append", default=[], metavar="PATH",
                        help="custom discovery root; repeatable, can be combined with --target")
    parser.add_argument("--home", type=Path, metavar="PATH", help="alternate home (default: HOME)")
    parser.add_argument("--only", action="append", default=[], metavar="SKILL",
                        help="operate on this skill name; repeatable")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--link", dest="mode", action="store_const", const="link", default="link",
                      help="symlink each skill to this checkout (default)")
    mode.add_argument("--copy", dest="mode", action="store_const", const="copy",
                      help="copy each skill and mark its checkout ownership")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true",
                        help="validate paths and scalar name/description in Convey YAML frontmatter")
    action.add_argument("--uninstall", action="store_true", help="remove only entries owned by this checkout")
    parser.add_argument("--dry-run", action="store_true", help="print planned changes without making them")
    args = parser.parse_args(argv)
    try:
        repo = Path(__file__).resolve().parent
        roots = target_roots(args)
        skills = discover_skills(repo, args.only)
        if args.check:
            errors = check_installations(roots, skills)
        else:
            actions, errors = plan_changes(args, roots, skills, repo)
            if not errors:
                apply_changes(actions, repo, args.dry_run)
    except (OSError, ValueError, RuntimeError) as exc:
        errors = [str(exc)]
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
