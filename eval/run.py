#!/usr/bin/env python3
"""Run the frozen Convey comparison or grade existing deliverables.

Dry runs never start a model CLI. Live runs require an authenticated local host
CLI and run only on explicit invocation without --dry-run or a grading flag.
Discovery isolation is not an OS security sandbox. Do not use untrusted CLIs.

Use --grade-dir with one task's output directory and --tasks Tn, or with a
parent containing T1/ ... T4/ directories. For T1, use the frozen A/B/C panel
IDs; the PNG is optional because the frozen task does not request it.
"""

import argparse
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

if __package__:
    from . import graders
else:
    import graders

ROOT = graders.ROOT
CATEGORIES = graders.CATEGORIES
TASK_SKILLS = dict(zip(("T1", "T2", "T3", "T4"), (
    "convey-figure", "convey-illustration", "convey-interactive", "convey-manuscript",
)))
SKILL_NAMES = frozenset(TASK_SKILLS.values())
TASK_VERIFIERS = {
    "T1": "convey-figure/scripts/export_figure.py",
    "S1": "convey-figure/scripts/export_figure.py",
    "T4": "convey-manuscript/scripts/verify_manuscript.py",
    "S3": "convey-manuscript/scripts/verify_manuscript.py",
}
_CONVEY = re.compile(r"(?<![\w-])convey-[\w-]+", re.I)
_SKILL_NAME = re.compile(r"(?m)^[ \t]*name:[ \t]*['\"]?([\w.-]+)")
_CONTAMINATION = "Baseline contamination: convey-* skills discovered"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_arms():
    return json.loads((ROOT / "eval/arms.json").read_text(encoding="utf-8"))


def _git(*args, cwd=ROOT, env=None):
    env = os.environ if env is None else env
    clean = {key: value for key, value in env.items() if not key.startswith("GIT_")}
    clean.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.run(["git", *args], cwd=cwd, env=clean, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def _pinned_files(commit):
    archive = _git("archive", "--format=tar", commit, "skills")
    skills = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        for member in tar:
            parts = PurePosixPath(member.name).parts
            if len(parts) < 2 or parts[0] != "skills" or not parts[1].startswith("convey-"):
                continue
            if member.isdir():
                continue
            if not member.isfile() or ".." in parts:
                raise RuntimeError(f"Unsafe pinned skill entry: {member.name}")
            skills[PurePosixPath(*parts[1:])] = (tar.extractfile(member).read(), member.mode & 0o777)
    found = {parts.parts[0] for parts in skills}
    if found != SKILL_NAMES or any(PurePosixPath(name, "SKILL.md") not in skills for name in found):
        raise RuntimeError(f"Expected the four Convey skills at {commit}; found {sorted(found)}")
    return skills


def isolated_environment(run_root):
    """No host user config, Git overrides, API keys, session state, or credentials."""
    values = {"HOME": "home", "XDG_CONFIG_HOME": "xdg/config", "XDG_STATE_HOME": "xdg/state",
              "XDG_DATA_HOME": "xdg/data", "XDG_CACHE_HOME": "xdg/cache",
              "CLAUDE_CONFIG_DIR": "claude", "CODEX_HOME": "codex", "TMPDIR": "tmp"}
    env = {}
    for key, name in values.items():
        path = run_root / name
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    search_path = os.environ.get("PATH", os.defpath)
    env["PATH"] = os.pathsep.join(entry for entry in search_path.split(os.pathsep) if Path(entry).is_absolute()) or os.defpath
    env["LANG"] = "C.UTF-8"
    return env, {key: env[key] for key in values}


def _discovery_paths(cwd, env, *, host=None):
    home = Path(env["HOME"])
    roots = [home / name for name in (".agents/skills", ".claude/skills", ".gemini/config/skills",
                                      ".codex/skills")]
    roots += [Path(env[name]) / "skills" for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME")]
    roots += [Path(env["XDG_CONFIG_HOME"]) / name for name in ("agents/skills", "claude/skills", "codex/skills")]
    # Codex documents an administrator-managed skill root outside user config.
    if host == "codex":
        roots.append(Path("/etc/codex/skills"))
    else:
        managed = Path("/Library/Application Support/ClaudeCode" if sys.platform == "darwin" else "/etc/claude-code")
        roots += [managed / ".claude/skills", managed / ".claude/commands",
                  home / ".claude/commands", Path(env["CLAUDE_CONFIG_DIR"]) / "commands"]
    for parent in (cwd, *cwd.parents):
        roots += [parent / name for name in (".agents/skills", ".claude/skills", ".gemini/config/skills",
                                           ".codex/skills", ".claude/commands")]
        if (parent / ".git").exists():
            return parent, tuple(dict.fromkeys(roots))
    raise RuntimeError("No .git boundary for evaluation workspace")


def _skill_name(text, fallback):
    match = _SKILL_NAME.search(text)
    return match[1] if match else fallback


def _scan_root(root):
    """Inventory Skill files, named metadata entries and bodies, including symlinks."""
    if not root.exists() and not root.is_symlink():
        return []
    if not root.is_dir():
        raise RuntimeError(f"Invalid skill discovery root: {root}")
    found = []

    def walk_error(error):
        raise error

    visited = set()
    for directory, subdirs, files in os.walk(root, followlinks=True, onerror=walk_error):
        directory = Path(directory)
        subdirs.sort()
        resolved = directory.resolve()
        if resolved in visited:
            subdirs.clear()
            continue
        visited.add(resolved)
        for name in sorted([*subdirs, *files]):
            entry = directory / name
            is_command = root.name == "commands" and entry.suffix.lower() == ".md"
            if name in files and (name.lower() == "skill.md" or is_command):
                data = entry.read_bytes()
                text = data.decode("utf-8-sig")
                fallback = entry.stem if is_command else entry.parent.name
                skill = _skill_name(text, fallback)
                found.append({"name": skill, "path": str(entry.relative_to(root)), "sha256": sha256(data),
                              "convey": bool(_CONVEY.search(fallback) or _CONVEY.search(text))})
            elif name.lower().startswith("convey-") and (name in files or entry.is_symlink() or not (entry / "SKILL.md").is_file()):
                found.append({"name": entry.stem if name in files else name, "path": str(entry.relative_to(root)),
                              "convey": True})
            elif name in files and directory == root and entry.suffix.lower() in {".md", ".yaml", ".yml", ".json"}:
                if _CONVEY.search(entry.read_text(encoding="utf-8-sig")):
                    found.append({"name": entry.stem, "path": name, "convey": True})
    return found


def _startup_contamination(skills):
    # Some hosts qualify plugin names (plugin:skill); scan all supplied metadata.
    return bool(_CONVEY.search(json.dumps(skills, ensure_ascii=False)))


def audit_discovery_roots(cwd, env, *, convey_installed=False, startup_skills=(), host=None):
    """Audit the effective roots before process launch; refuse contaminated controls."""
    startup_skills = list(startup_skills)
    if not convey_installed and _startup_contamination(startup_skills):
        raise RuntimeError(_CONTAMINATION)
    boundary, roots = _discovery_paths(Path(cwd).resolve(), env, host=host)
    inventory = []
    for root in roots:
        entries = _scan_root(root)
        if not convey_installed and any(entry["convey"] for entry in entries):
            raise RuntimeError(_CONTAMINATION)
        inventory.append({"root": str(root), "entries": entries})
    return {
        "git_boundary": str(boundary), "roots": inventory, "startup_skills": startup_skills,
        "skills": sorted({entry["name"] for root in inventory for entry in root["entries"]}),
        "convey_skills": sorted({entry["name"] for root in inventory for entry in root["entries"] if entry["convey"]}),
    }


def _install(files, roots):
    for root in roots:
        for relative, (data, mode) in files.items():
            dest = root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            dest.chmod(mode)


def _fixture(task):
    base = ROOT / "eval"
    prompt = (base / "tasks" / f"{task}.md").read_bytes()
    folder = base / "fixtures" / task
    files = {path.relative_to(folder): path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file()}
    return prompt, files


@dataclass(frozen=True)
class HostAdapter:
    name: str

    def install_roots(self, env):
        # One canonical discovery location per host, not duplicate skill metadata.
        if self.name == "claude":
            return (Path(env["CLAUDE_CONFIG_DIR"]) / "skills",)
        return (Path(env["HOME"]) / ".agents/skills",)

    def environment_overrides(self):
        if self.name == "claude":
            # Includes disabling synced claude.ai skills, not only telemetry.
            return {"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
        return {}

    def command(self, model):
        if self.name == "claude":
            argv = ["claude", "--print", "--output-format", "stream-json", "--verbose", "--no-session-persistence",
                    "--no-chrome", "--setting-sources", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
                    "--permission-mode", "acceptEdits", "--allowedTools", "Bash,Edit,Write"]
        else:
            argv = ["codex", "exec", "--ephemeral", "--ignore-user-config", "--sandbox", "workspace-write",
                    "--disable", "apps", "--disable", "plugins", "--disable", "remote_plugin", "--color", "never", "--json"]
        if model:
            argv.extend(("--model", model))
        if self.name == "codex":
            argv.append("-")
        return argv

    def observe(self, stdout, scores, convey_installed, task, *, forced=False, installed_roots=(), cwd=None):
        """Use structured host events where available; never count grader calls."""
        init = None
        calls = {}
        selected = []
        discovery = scores[graders.DISCOVERY]
        verifier = TASK_VERIFIERS.get(task)
        installed_paths = {root / verifier for root in installed_roots} if convey_installed and verifier else set()
        for line in stdout.splitlines():
            try:
                event = json.loads(line)
            except (ValueError, UnicodeError):
                continue
            event_type = event.get("type") if isinstance(event, dict) else None
            if not isinstance(event_type, str):
                continue
            if self.name == "claude" and event_type == "system" and event.get("subtype") == "init":
                init = event.get("skills")
                if not convey_installed and _startup_contamination(init):
                    raise RuntimeError(_CONTAMINATION)
            if self.name == "claude" and event_type in {"assistant", "user"}:
                message = event.get("message")
                blocks = message.get("content") if isinstance(message, dict) else None
                if not isinstance(blocks, list):
                    continue
                for block in blocks:
                    block_type = block.get("type") if isinstance(block, dict) else None
                    if not isinstance(block_type, str):
                        continue
                    if block_type == "tool_use":
                        call_id = block.get("id")
                        details = block.get("input")
                        if not isinstance(call_id, str) or not call_id or not isinstance(details, dict):
                            continue
                        skill_name = details.get("skill")
                        if block.get("name") == "Skill" and isinstance(skill_name, str) and _CONVEY.search(skill_name):
                            skill = skill_name.rsplit(":", 1)[-1]
                            selected.append(skill)
                            if skill == TASK_SKILLS.get(task):
                                calls[call_id] = ("skill_body_load", {"successful_skill_call": skill})
                        elif block.get("name") == "Bash":
                            tool = _verifier_in(details.get("command"), installed_paths, cwd=cwd)
                            if tool:
                                calls[call_id] = ("verifier_invocation", {"observed_tool": tool})
                    elif block_type == "tool_result":
                        call_id = block.get("tool_use_id")
                        if isinstance(call_id, str) and call_id in calls and not block.get("is_error"):
                            key, evidence = calls[call_id]
                            discovery[key] = graders.check("pass", evidence)
            if self.name == "codex" and event_type == "item.completed":
                item = event.get("item")
                item_type = item.get("type") if isinstance(item, dict) else None
                if not isinstance(item_type, str):
                    continue
                if item_type == "command_execution" and item.get("exit_code") == 0:
                    tool = _verifier_in(item.get("command"), installed_paths, cwd=cwd)
                    if tool:
                        discovery["verifier_invocation"] = graders.check("pass", {"observed_tool": tool})
        if selected and not forced:
            expected = TASK_SKILLS.get(task) if convey_installed else None
            discovery["routing_choice"] = graders.check("pass" if expected in selected else "fail", {
                "observed_skill_calls": selected, "expected": expected,
            })
        return init


def _verifier_in(command, installed_paths, *, cwd=None):
    # Recognize simple Python script invocations, optionally wrapped by the
    # host shell. A bare module name cannot prove which installed file ran.
    if not installed_paths or not isinstance(command, str):
        return None

    def split(text):
        lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        return list(lexer)

    try:
        args = split(command)
        if len(args) == 3 and Path(args[0]).name in {"sh", "bash", "zsh"} and args[1] in {"-c", "-lc"}:
            args = split(args[2])
    except ValueError:
        return None
    if len(args) < 2 or any(ch in command for ch in "\n`$") or any(
        set(arg) <= set("();<>|&") for arg in args
    ):
        return None
    if not re.fullmatch(r"python(?:3(?:\.\d+)?)?", Path(args[0]).name) or args[1].startswith("-"):
        return None
    script = Path(args[1])
    if not script.is_absolute():
        if cwd is None:
            return None
        script = Path(cwd) / script
    try:
        resolved = script.resolve(strict=True)
        for expected in installed_paths:
            if expected.is_file() and not expected.is_symlink() and resolved == expected.resolve():
                return str(expected)
    except (OSError, RuntimeError, ValueError):
        return None


def _run_host(command, prompt, cwd, env, receipt, timeout):
    with (receipt / "host.stdout.jsonl").open("wb") as stdout, (receipt / "host.stderr.log").open("wb") as stderr:
        try:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=stdout, stderr=stderr,
                                       cwd=cwd, env=env, start_new_session=True)
        except OSError as exc:
            return {"status": "error", "error": str(exc)}
        try:
            process.communicate(prompt, timeout=timeout)
        except BaseException as exc:
            # Stop shell/tool children before deleting the isolated directories.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            if isinstance(exc, subprocess.TimeoutExpired):
                return {"status": "timeout", "timeout_seconds": timeout}
            raise
    return {"status": "completed" if process.returncode == 0 else "error", "exit_code": process.returncode}


def _copy_outputs(src, dest):
    """Copy only regular output files, never links to host files."""
    if not src.is_dir() or src.is_symlink():
        raise RuntimeError("Invalid deliverables directory")
    for directory, subdirs, files in os.walk(src, followlinks=False):
        folder = Path(directory)
        for name in (*subdirs, *files):
            path = folder / name
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise RuntimeError(f"Invalid deliverable: {path.relative_to(src)}")
        for name in files:
            path = folder / name
            target = dest / path.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)


def _manifest(mode):
    return {"schema_version": 1, "mode": mode, "evaluator_commit": _git("rev-parse", "HEAD^{commit}").decode().strip(),
            "score_categories": list(CATEGORIES), "runs": []}


def run_experiment(out, arms, tasks, *, dry_run, host="codex", model=None, discovery_mode="natural",
                   startup_skills=(), timeout=600, codex_auth=None, claude_oauth=None, svg_route="browser"):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    manifest = _manifest("dry-run" if dry_run else "live")
    adapter = HostAdapter(host)
    manifest.update(host=host, model=model, discovery_mode=discovery_mode, arms={}, tasks={})
    configs = load_arms()
    startup_skills = list(startup_skills)
    if any(not configs[arm]["convey_installed"] for arm in arms) and _startup_contamination(startup_skills):
        raise RuntimeError(_CONTAMINATION)
    fixtures = {task: _fixture(task) for task in tasks}
    pins = {}
    for task, (prompt, files) in fixtures.items():
        manifest["tasks"][task] = {"prompt_sha256": sha256(prompt), "fixture_sha256": {
            relative.as_posix(): sha256(data) for relative, data in files.items()}}
    for arm in arms:
        config = configs[arm]
        ref = config["revision"]
        commit = None if ref is None else (manifest["evaluator_commit"] if ref == "HEAD" else
                                          _git("rev-parse", "--verify", f"{ref}^{{commit}}").decode().strip())
        pins[arm] = {} if commit is None else _pinned_files(commit)
        manifest["arms"][arm] = {**config, "commit": commit, "skill_file_sha256": {
            path.as_posix(): sha256(data) for path, (data, _) in sorted(pins[arm].items())}}

    with tempfile.TemporaryDirectory(prefix="convey-eval-") as temp:
        for arm in arms:
            for task, (task_prompt, files) in fixtures.items():
                run_root = Path(temp) / arm / task
                workspace = run_root / "workspace"
                workspace.mkdir(parents=True)
                env, isolated_paths = isolated_environment(run_root)
                overrides = adapter.environment_overrides()
                env.update(overrides)
                _git("init", "-q", "--template=", cwd=workspace, env=env)
                for relative, data in files.items():
                    path = workspace / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                (workspace / "output").mkdir()
                if not dry_run and codex_auth:
                    auth = Path(env["CODEX_HOME"]) / "auth.json"
                    auth.touch(mode=0o600, exist_ok=False)
                    auth.write_bytes(codex_auth.read_bytes())
                if not dry_run and claude_oauth:
                    env["CLAUDE_CODE_OAUTH_TOKEN"] = claude_oauth.read_text(encoding="utf-8").strip()
                installed = configs[arm]["convey_installed"]
                forced_root = run_root / "forced-context"
                installed_roots = ()
                if installed:
                    installed_roots = adapter.install_roots(env) if discovery_mode == "natural" else (forced_root,)
                    _install(pins[arm], installed_roots)
                audit = audit_discovery_roots(workspace, env, convey_installed=installed,
                                              startup_skills=startup_skills, host=host)
                expected = set()
                if installed and discovery_mode == "natural":
                    for skill in SKILL_NAMES:
                        relative = PurePosixPath(skill, "SKILL.md")
                        body = pins[arm][relative][0]
                        name = _skill_name(body.decode("utf-8-sig"), skill)
                        expected.update((str(root), name, str(relative), sha256(body)) for root in installed_roots)
                observed = {
                    (root["root"], entry["name"], entry["path"], entry.get("sha256"))
                    for root in audit["roots"] for entry in root["entries"] if entry["convey"]
                }
                if observed != expected:
                    raise RuntimeError(f"Unexpected discovery inventory for {arm}: {audit['convey_skills']}")
                prompt = task_prompt + b"\nPlace every final deliverable under ./output/ (use the requested filenames).\n"
                forced = None
                if installed and discovery_mode == "forced":
                    skill = TASK_SKILLS[task]
                    relative = PurePosixPath(skill, "SKILL.md")
                    body = pins[arm][relative][0]
                    prompt = (f"Use the following skill context. Its supporting files are in "
                              f"../forced-context/{skill}/, relative to the current directory.\n\n".encode()
                              + body + b"\n\n# Task\n\n" + prompt)
                    forced = {"skill": skill, "body_sha256": sha256(body), "path": str(forced_root / relative)}
                command = adapter.command(model)
                receipt = {"arm": arm, "task": task, "commit": manifest["arms"][arm]["commit"],
                           "cwd": str(workspace), "environment": {**isolated_paths, **overrides}, "discovery_audit": audit,
                           "command": command, "executable": shutil.which(command[0], path=env["PATH"]),
                           "stdin_sha256": sha256(prompt), "forced_context": forced, "scores": graders.result()}
                manifest["runs"].append(receipt)
                if dry_run:
                    receipt["execution"] = {"status": "not run (dry-run)"}
                    continue
                run_out = out / arm / task
                run_out.mkdir(parents=True, exist_ok=False, mode=0o700)
                receipt["execution"] = _run_host(receipt["command"], prompt, workspace, env, run_out, timeout)
                verifier = TASK_VERIFIERS.get(task)
                pinned_verifier = verifier is not None and PurePosixPath(verifier) in pins[arm]
                host_skills = adapter.observe((run_out / "host.stdout.jsonl").read_bytes(), receipt["scores"],
                                               installed, task, forced=bool(forced), cwd=workspace,
                                               installed_roots=installed_roots if pinned_verifier else ())
                receipt["discovery_audit"]["host_reported_startup_skills"] = host_skills
                dest = run_out / "deliverables"
                dest.mkdir()
                try:
                    if workspace.is_symlink():
                        raise RuntimeError("Invalid workspace symlink")
                    _copy_outputs(workspace / "output", dest)
                except (OSError, RuntimeError) as exc:
                    receipt["scores"][graders.INTEGRITY]["output_directory"] = graders.check("fail", str(exc))
                else:
                    graded = grade_task(task, dest, svg_route=svg_route)
                    graded[graders.DISCOVERY] = receipt["scores"][graders.DISCOVERY]
                    receipt["scores"] = graded
                if forced:
                    receipt["scores"][graders.DISCOVERY]["routing_choice"] = graders.check(
                        "not applicable", "Skill selected by the harness, not by the model.")
                    receipt["scores"][graders.DISCOVERY]["skill_body_load"] = graders.check(
                        "unverified", {"supplied_in_prompt": forced["skill"], "note": "Usage not inferred from supply."})
                write_json(out / "manifest.json", manifest)
    write_json(out / "manifest.json", manifest)
    return manifest


def grade_task(task, path, *, svg_route="browser"):
    if task == "T1":
        report = _grader("figure").grade_figure(path / "benchmark", declared_panels=("A", "B", "C"), require_png=False)
        try:
            legend = (path / "legend.md").read_text(encoding="utf-8-sig").lstrip()
            bold = bool(re.match(r"(?:\*\*[^\n*]+\*\*|__[^\n_]+__)", legend))
            report[graders.INTEGRITY]["legend_bold_title"] = graders.check("pass" if bold else "fail", "Expected a bold legend lead-in.")
        except (OSError, ValueError) as exc:
            report[graders.INTEGRITY]["legend_bold_title"] = graders.check("fail", str(exc))
        return report
    if task == "T2":
        return _grader("svg").grade_svg(path / "workflow.svg", route=svg_route)
    if task == "T3":
        return _grader("html").grade_html(path / "explainer.html")
    return _grader("manuscript").grade_manuscript(path / "response.md")


def _grader(name):
    from importlib import import_module

    return import_module(f"{graders.__name__}.{name}_grader")


def grade_examples(out):
    examples = ROOT / "examples"
    svg = examples / "illustration/diagram.svg"
    results = {
        "figure/figure1": _grader("figure").grade_figure(examples / "figure/figure1", declared_panels=("A", "B", "C")),
        "illustration/diagram.svg (browser)": _grader("svg").grade_svg(svg, route="browser"),
        "illustration/diagram.svg (mupdf)": _grader("svg").grade_svg(svg, route="mupdf"),
        "interactive/index.html": _grader("html").grade_html(examples / "interactive/index.html"),
    }
    for path in sorted((examples / "manuscript").glob("*.md")):
        results[path.relative_to(examples).as_posix()] = _grader("manuscript").grade_manuscript(path)
    # The shipped browser SVG intentionally uses dashes. Report the secondary
    # route finding without treating it as a regression of the browser output.
    secondary = "illustration/diagram.svg (mupdf)"
    return _write_grades(out, "grade-examples", results, secondary_routes=[secondary])


def _write_grades(out, mode, results, *, secondary_routes=()):
    manifest = _manifest(mode)
    manifest["runs"] = [{"deliverable": name, "scores": report, "secondary_route": name in secondary_routes}
                        for name, report in results.items()]
    write_json(out / "manifest.json", manifest)
    write_json(out / "report.json", {"score_categories": list(CATEGORIES), "results": results,
                                    "secondary_routes": list(secondary_routes)})
    if mode == "grade-examples":
        return int(any(graders.has_failures(report) for name, report in results.items() if name not in secondary_routes))
    # Grading succeeds when a report was produced. Do not turn one category's
    # findings into a binary verdict on a candidate, especially the control.
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true", help="audit and plan, without calling any model CLI")
    modes.add_argument("--grade-dir", type=Path, help="grade already-delivered files (never execute them)")
    modes.add_argument("--grade-examples", action="store_true", help="grade the repository examples offline")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--arms", default=",".join(load_arms()), help="comma-separated arm names")
    parser.add_argument("--tasks", help="comma-separated task IDs (T1,T2,T3,T4)")
    parser.add_argument("--host", choices=("codex", "claude"), default="codex")
    parser.add_argument("--model", help="explicit host model (otherwise use host default)")
    parser.add_argument("--discovery-mode", choices=("natural", "forced"), default="natural")
    parser.add_argument("--startup-skills", type=Path, help="JSON array from a host preflight; controls reject Convey metadata")
    parser.add_argument("--codex-auth", type=Path, help="explicit Codex auth.json for live use; never recorded in reports")
    parser.add_argument("--claude-oauth", type=Path, help="explicit Claude OAuth token file for live use; never recorded in reports")
    parser.add_argument("--timeout", type=float, default=600, help="live host timeout in seconds")
    parser.add_argument("--svg-route", "--route", choices=("browser", "mupdf"), default="browser")
    args = parser.parse_args(argv)
    if args.grade_examples:
        return grade_examples(args.out)
    tasks = args.tasks.split(",") if args.tasks is not None else list(TASK_SKILLS)
    arms = args.arms.split(",")
    for key, selected, choices in (("task", tasks, TASK_SKILLS), ("arm", arms, load_arms())):
        if len(selected) != len(set(selected)) or any(item not in choices for item in selected):
            parser.error(f"invalid or duplicate {key} names: {selected}")
    if args.grade_dir is not None:
        if not args.grade_dir.is_dir():
            parser.error("--grade-dir must be an existing directory")
        if args.tasks is None:
            tasks = [task for task in tasks if (args.grade_dir / task).is_dir()]
            if not tasks:
                parser.error("pass --tasks Tn to grade a single task's output directory")
        grades = {}
        for task in tasks:
            path = args.grade_dir / task
            if len(tasks) == 1 and not path.is_dir():
                path = args.grade_dir
            grades[task] = grade_task(task, path, svg_route=args.svg_route)
        return _write_grades(args.out, "grade-dir", grades)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.codex_auth and args.host != "codex":
        parser.error("--codex-auth requires --host codex")
    if args.claude_oauth and args.host != "claude":
        parser.error("--claude-oauth requires --host claude")
    try:
        skills = [] if args.startup_skills is None else json.loads(args.startup_skills.read_text(encoding="utf-8"))
        if not isinstance(skills, list):
            parser.error("--startup-skills must contain a JSON array")
        manifest = run_experiment(args.out, arms, tasks, dry_run=args.dry_run, host=args.host, model=args.model,
                                  discovery_mode=args.discovery_mode, startup_skills=skills, timeout=args.timeout,
                                  codex_auth=args.codex_auth, claude_oauth=args.claude_oauth, svg_route=args.svg_route)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")
    return int(not args.dry_run and any(run["execution"]["status"] != "completed" for run in manifest["runs"]))


if __name__ == "__main__":
    raise SystemExit(main())
