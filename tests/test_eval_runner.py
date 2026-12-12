"""Regression tests for the evaluator; no real host CLI or API is invoked."""

import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
from importlib import import_module
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = {"convey-figure", "convey-illustration", "convey-interactive", "convey-manuscript"}
CATEGORIES = {"universal_scientific_correctness", "deliverable_integrity", "convey_specific_compliance", "discovery_and_adoption"}


@pytest.fixture(scope="module")
def runner():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(ROOT))
        yield import_module("eval.run")


def cli(*args, env=None, no_site=False):
    interpreter = [sys.executable, "-S"] if no_site else [sys.executable]
    return subprocess.run([*interpreter, str(ROOT / "eval/run.py"), *map(str, args)],
                          cwd=ROOT, capture_output=True, text=True, env=env, check=False)


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")
    return path


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def assert_schema(scores):
    assert CATEGORIES <= scores.keys()
    for category in CATEGORIES:
        for check in scores[category].values():
            assert set(check) == {"status", "evidence"}
            assert check["status"] in {"pass", "fail", "unverified", "not applicable"}


def test_arms_are_pinned(runner):
    arms = runner.load_arms()
    assert set(arms) == {"baseline", "v1", "v1.4", "v1.5"}
    assert arms["baseline"]["revision"] is None and not arms["baseline"]["convey_installed"]
    assert arms["v1"]["revision"] == "376d50734e112be4f178825098138718b695c075"
    assert arms["v1.4"]["revision"] == "9407e78c981663497b9afffb42d12daef483ead2"
    assert arms["v1.5"]["revision"] == "HEAD"
    assert all(arm["convey_installed"] for name, arm in arms.items() if name != "baseline")


def test_dry_run_discovers_only_pins_even_inside_contaminated_host(tmp_path):
    home = tmp_path / "home"
    put(home / ".agents/skills/convey-host/SKILL.md", "---\nname: convey-host\n---\n")
    outer = tmp_path / "outer"
    put(outer / ".agents/skills/convey-outer/SKILL.md", "---\nname: convey-outer\n---\n")
    (outer / ".git").mkdir()
    no_calls = put(tmp_path / "bin/codex", f"#!/bin/sh\ntouch '{tmp_path / 'unexpected-call'}'\nexit 99\n")
    no_calls.chmod(0o755)
    env = {**os.environ, "HOME": str(home), "TMPDIR": str(outer),
           "PATH": f"{no_calls.parent}{os.pathsep}{os.environ['PATH']}"}
    out = tmp_path / "dry"
    proc = cli("--dry-run", "--arms", "baseline,v1,v1.4,v1.5", "--tasks", "T1,T2,T3,T4", "--out", out,
               env=env, no_site=True)
    assert proc.returncode == 0, proc.stderr
    assert not (tmp_path / "unexpected-call").exists()
    manifest = load(out / "manifest.json")
    assert len(manifest["runs"]) == 16
    assert set(manifest["score_categories"]) == CATEGORIES
    for task, task_info in manifest["tasks"].items():
        assert task_info["prompt_sha256"] == hashlib.sha256((ROOT / "eval/tasks" / f"{task}.md").read_bytes()).hexdigest()
        fixtures = ROOT / "eval/fixtures" / task
        assert task_info["fixture_sha256"] == {
            item.name: hashlib.sha256(item.read_bytes()).hexdigest() for item in fixtures.iterdir()
        }
    for entry in manifest["runs"]:
        assert_schema(entry["scores"])
        assert entry["execution"]["status"] == "not run (dry-run)"
        assert entry["command"][0:2] == ["codex", "exec"]
        directory = Path(entry["cwd"])
        assert Path(entry["discovery_audit"]["git_boundary"]) == directory.resolve()
        assert Path(outer).resolve() in directory.resolve().parents
        assert not directory.exists()
        isolated = entry["environment"]
        required = {"HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME"}
        assert required <= isolated.keys()
        for key in required:
            assert Path(isolated[key]).parent == directory.parent or directory.parent in Path(isolated[key]).parents
            assert not Path(isolated[key]).exists()
        audited = {Path(root["root"]) for root in entry["discovery_audit"]["roots"]}
        assert home / ".agents/skills" not in audited
        assert outer.resolve() / ".agents/skills" not in audited
        found = entry["discovery_audit"]["convey_skills"]
        if entry["arm"] == "baseline":
            assert entry["commit"] is None and found == []
        else:
            assert set(found) == SKILLS
            for root in entry["discovery_audit"]["roots"]:
                for skill in root["entries"]:
                    pinned = subprocess.check_output(["git", "show", f"{entry['commit']}:skills/{skill['path']}"], cwd=ROOT)
                    assert hashlib.sha256(pinned).hexdigest() == skill["sha256"]


@pytest.mark.parametrize("scope", ["home", "claude", "codex", "ancestor", "body", "metadata", "command", "startup"])
def test_baseline_contamination_fails_closed(tmp_path, runner, scope):
    workspace = tmp_path / "workspace"
    cwd = workspace / "nested/task"
    cwd.mkdir(parents=True)
    (workspace / ".git").mkdir()
    env, _ = runner.isolated_environment(tmp_path / "isolated")
    locations = {
        "home": Path(env["HOME"]) / ".gemini/config/skills/convey-foreign/SKILL.md",
        "claude": Path(env["CLAUDE_CONFIG_DIR"]) / "skills/convey-foreign/SKILL.md",
        "codex": Path(env["CODEX_HOME"]) / "skills/convey-foreign/SKILL.md",
        "ancestor": workspace / ".agents/skills/convey-foreign/SKILL.md",
    }
    startup = []
    if scope in locations:
        put(locations[scope], "body without metadata")
    elif scope == "body":
        put(cwd / ".claude/skills/alias/SKILL.md", "---\nname: alias\n---\n# convey-figure\n")
    elif scope == "metadata":
        put(workspace / ".claude/skills/index.json", '{"name": "convey-figure"}')
    elif scope == "command":
        put(cwd / ".claude/commands/subdir/alias.md", "# convey-illustration")
    else:
        startup = [{"name": "plugin:convey-manuscript"}]
    with pytest.raises(RuntimeError, match=r"^Baseline contamination: convey-\* skills discovered$"):
        runner.audit_discovery_roots(cwd, env, startup_skills=startup)


def test_supplied_startup_inventory_refuses_live_before_exec(tmp_path):
    metadata = put(tmp_path / "startup.json", '[{"name": "convey-figure"}]')
    script = put(tmp_path / "bin/codex", f"#!/bin/sh\ntouch '{tmp_path / 'unexpected-call'}'\n")
    script.chmod(0o755)
    env = {**os.environ, "PATH": f"{script.parent}{os.pathsep}{os.environ['PATH']}"}
    out = tmp_path / "out"
    proc = cli("--startup-skills", metadata, "--arms", "baseline", "--tasks", "T1", "--out", out, env=env)
    assert proc.returncode == 1
    assert "Baseline contamination: convey-* skills discovered" in proc.stderr
    assert not (tmp_path / "unexpected-call").exists()
    assert not (out / "manifest.json").exists()


def test_forced_context_does_not_change_natural_inventory(tmp_path, runner):
    manifest = runner.run_experiment(tmp_path / "dry", ["baseline", "v1.4"], ["T2"], dry_run=True,
                                     discovery_mode="forced", host="claude", model="example-model")
    baseline, treated = manifest["runs"]
    assert baseline["forced_context"] is None
    assert treated["forced_context"]["skill"] == "convey-illustration"
    assert baseline["stdin_sha256"] != treated["stdin_sha256"]
    assert all(run["discovery_audit"]["skills"] == [] for run in manifest["runs"])
    assert treated["command"][0] == "claude" and treated["command"][-2:] == ["--model", "example-model"]


def test_natural_inventory_matches_pinned_declared_name(tmp_path, runner, monkeypatch):
    pinned = runner._pinned_files(runner.load_arms()["v1.4"]["revision"])
    body_path = runner.PurePosixPath("convey-figure/SKILL.md")
    data, mode = pinned[body_path]
    alias = "convey-figure-alias"
    data = data.replace(b"name: convey-figure\n", f"name: {alias}\n".encode(), 1)
    assert f"name: {alias}\n".encode() in data
    pinned[body_path] = (data, mode)
    monkeypatch.setattr(runner, "_pinned_files", lambda commit: pinned)
    manifest = runner.run_experiment(tmp_path / "out", ["v1.4"], ["T1"], dry_run=True)
    audit = manifest["runs"][0]["discovery_audit"]
    assert set(audit["convey_skills"]) == SKILLS - {"convey-figure"} | {alias}
    entry = next(entry for root in audit["roots"] for entry in root["entries"] if entry["name"] == alias)
    assert entry["path"] == str(body_path)
    assert entry["sha256"] == hashlib.sha256(data).hexdigest()


def test_live_plumbing_uses_isolated_paths_and_never_grades_fixture_as_output(tmp_path):
    script = put(tmp_path / "bin/claude", f"#!{sys.executable}\n" + '''
import json
import os
import sys
from pathlib import Path
assert Path('.git').is_dir()
assert Path('workflow.md').is_file()
assert not any('API_KEY' in var for var in os.environ)
assert Path(os.environ['HOME']).is_dir()
assert Path(os.environ['CODEX_HOME']).is_dir()
assert os.environ['CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC'] == '1'
skill = Path(os.environ['CLAUDE_CONFIG_DIR']) / 'skills/convey-illustration/SKILL.md'
assert skill.is_file()
assert '<svg' not in sys.stdin.read()
print(json.dumps({'type': 'system', 'subtype': 'init', 'skills': ['convey-illustration']}))
print(json.dumps({'type': 'assistant', 'message': {'content': [
    {'type': 'tool_use', 'name': 'Skill', 'id': 'read', 'input': {'skill': 'convey-illustration'}},
]}}))
print(json.dumps({'type': 'user', 'message': {'content': [
    {'type': 'tool_result', 'tool_use_id': 'read', 'content': 'skill body'},
]}}))
Path('output/workflow.svg').write_text('<svg viewBox="0 0 10 10"><text>Diagram</text></svg>')
''')
    script.chmod(0o755)
    env = {**os.environ, "PATH": f"{script.parent}{os.pathsep}{os.environ['PATH']}", "ANTHROPIC_API_KEY": "not-forwarded"}
    out = tmp_path / "live"
    run = cli("--out", out, "--arms", "v1.4", "--tasks", "T2", "--host", "claude", env=env)
    assert run.returncode == 0, run.stderr
    receipt = load(out / "manifest.json")["runs"][0]
    assert receipt["discovery_audit"]["host_reported_startup_skills"] == ["convey-illustration"]
    assert receipt["scores"]["discovery_and_adoption"]["routing_choice"]["status"] == "pass"
    assert receipt["scores"]["discovery_and_adoption"]["skill_body_load"]["status"] == "pass"
    assert receipt["scores"]["discovery_and_adoption"]["verifier_invocation"]["status"] == "unverified"
    deliverables = out / "v1.4/T2/deliverables"
    assert [p.name for p in deliverables.iterdir()] == ["workflow.svg"]
    grades = tmp_path / "grades"
    graded = cli("--grade-dir", deliverables, "--tasks", "T2", "--out", grades)
    assert graded.returncode == 0, graded.stderr
    assert_schema(load(grades / "report.json")["results"]["T2"])


def test_runtime_skill_metadata_also_invalidates_baseline(runner):
    scores = runner.graders.result()
    log = b'{"type":"system","subtype":"init","skills":["plugin:convey-figure"]}\n'
    with pytest.raises(RuntimeError, match="Baseline contamination"):
        runner.HostAdapter("claude").observe(log, scores, False, "T1")


def jsonl(*events):
    return "\n".join(json.dumps(event) for event in events).encode()


@pytest.mark.parametrize(("task", "command_kind", "status"), [
    ("T1", "review_counterexample", "unverified"),
    ("T1", "uninstalled_same_name", "unverified"),
    ("T1", "installed_manuscript", "unverified"),
    ("T1", "echo", "unverified"),
    ("T1", "installed_figure", "pass"),
    ("S1", "installed_figure", "pass"),
    ("T4", "installed_manuscript", "pass"),
    ("S3", "installed_manuscript", "pass"),
    ("T2", "installed_figure", "unverified"),
])
def test_verifier_trace_scoped_to_task_and_installed_path(tmp_path, runner, task, command_kind, status):
    installed = tmp_path / "isolated skills"
    figure = put(installed / "convey-figure/scripts/export_figure.py", "# pinned script\n")
    manuscript = put(installed / "convey-manuscript/scripts/verify_manuscript.py", "# pinned script\n")
    unrelated = put(tmp_path / "uninstalled/convey-figure/scripts/export_figure.py", "# unrelated script\n")
    commands = {
        "review_counterexample": "python3 /tmp/verify_manuscript.py response.md",
        "uninstalled_same_name": shlex.join(["python3", str(unrelated), "--validate", "benchmark"]),
        "installed_figure": shlex.join(["/bin/zsh", "-lc", shlex.join(["python3", str(figure), "--validate", "benchmark"])]),
        "installed_manuscript": shlex.join(["python3", str(manuscript), "response.md"]),
        "echo": shlex.join(["echo", f"python3 {figure} --validate benchmark"]),
    }
    trace = jsonl({"type": "item.completed", "item": {
        "type": "command_execution", "exit_code": 0, "command": commands[command_kind],
    }})
    scores = runner.graders.result()
    runner.HostAdapter("codex").observe(trace, scores, True, task, installed_roots=(installed,))
    receipt = scores[runner.graders.DISCOVERY]["verifier_invocation"]
    assert receipt["status"] == status
    if status == "pass":
        assert receipt["evidence"]["observed_tool"] in {str(figure), str(manuscript)}


def test_unhashable_trace_types_are_ignored(runner):
    scores = runner.graders.result()
    claude = runner.HostAdapter("claude")
    assert claude.observe(b'{"type": []}\n', scores, True, "T1") is None
    assert claude.observe(jsonl({"type": "assistant", "message": {"content": [{"type": []}]}}),
                          scores, True, "T1") is None
    codex = runner.HostAdapter("codex")
    assert codex.observe(jsonl({"type": "item.completed", "item": {"type": [], "exit_code": 0}}),
                         scores, True, "T1") is None
    assert scores == runner.graders.result()


def test_claude_trace_with_missing_tool_ids_does_not_crash_or_inflate_adoption(tmp_path, runner):
    root = tmp_path / "installed"
    script = put(root / "convey-figure/scripts/export_figure.py", "# pinned script\n")
    calls = {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Skill", "input": {"skill": "convey-figure"}},
        {"type": "tool_use", "name": "Bash", "input": {"command": f"python3 {script} --validate benchmark"}},
    ]}}
    results = {"type": "user", "message": {"content": [
        {"type": "tool_result"}, {"type": "tool_result", "tool_use_id": []},
    ]}}
    scores = runner.graders.result()
    adapter = runner.HostAdapter("claude")
    adapter.observe(jsonl(calls, results), scores, True, "T1", installed_roots=(root,))
    assert scores[runner.graders.DISCOVERY]["skill_body_load"]["status"] == "unverified"
    assert scores[runner.graders.DISCOVERY]["verifier_invocation"]["status"] == "unverified"
    calls["message"]["content"][1]["id"] = "observed"
    results["message"]["content"].append({"type": "tool_result", "tool_use_id": "observed"})
    adapter.observe(jsonl(calls, results), scores, True, "T1", installed_roots=(root,))
    assert scores[runner.graders.DISCOVERY]["verifier_invocation"]["status"] == "pass"


def test_example_graders(tmp_path, runner):
    proc = cli("--grade-examples", "--out", tmp_path)
    assert proc.returncode == 0, proc.stderr or (tmp_path / "report.json").read_text()
    results = load(tmp_path / "report.json")["results"]
    assert set(results) == {"figure/figure1", "interactive/index.html", "illustration/diagram.svg (browser)",
                            "illustration/diagram.svg (mupdf)", "manuscript/results.md", "manuscript/rebuttal.md",
                            "manuscript/source-notes.md"}
    for name, grades in results.items():
        assert_schema(grades)
        if not name.endswith("(mupdf)"):
            assert not runner.graders.has_failures(grades)
    assert results["figure/figure1"]["deliverable_integrity"]["pdf"]["status"] == "pass"
    assert results["manuscript/results.md"]["universal_scientific_correctness"]["inventory_summary"]["status"] == "unverified"
    browser = results["illustration/diagram.svg (browser)"]["deliverable_integrity"]["route_compatibility"]
    mupdf = results["illustration/diagram.svg (mupdf)"]["deliverable_integrity"]["route_compatibility"]
    assert browser["evidence"]["stroke-dasharray"]["detail"] == "allowed (browser route)"
    assert mupdf["status"] == "fail" and mupdf["evidence"]["stroke-dasharray"]["count"] > 0


def test_small_svg_groups_optional_and_route_features(tmp_path, runner):
    svg = runner._grader("svg")
    path = put(tmp_path / "small.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20">'
               '<style>.line { stroke-dasharray: 1 2 }</style><marker id="m"/><text>Edit</text></svg>')
    browser = svg.grade_svg(path, route="browser")
    mupdf = svg.grade_svg(path, route="mupdf")
    assert browser["named_groups"] == []
    assert not runner.graders.has_failures(browser)
    for name in ("marker", "class_based_style", "stroke-dasharray"):
        assert mupdf["deliverable_integrity"]["route_compatibility"]["evidence"][name]["count"] == 1
    assert runner.graders.has_failures(mupdf)
    path.write_text('<svg viewBox="0 0 -10 10"><image href="data:image/png;base64,x"/></svg>', encoding="utf-8")
    graded = svg.grade_svg(path)["deliverable_integrity"]
    assert all(graded[key]["status"] == "fail" for key in ("view_box", "live_text", "embedded_raster"))


def test_html_only_resource_network_urls_motion_and_runtime(tmp_path, runner):
    html = runner._grader("html")
    path = put(tmp_path / "index.html", '<!doctype html><svg xmlns="http://www.w3.org/2000/svg"></svg>'
               '<a href="https://example.com/citation">Paper</a><style>/* animation: spin 1s */</style>')
    scores = html.grade_html(path)
    assert not runner.graders.has_failures(scores)
    assert scores["deliverable_integrity"]["reduced_motion"]["status"] == "not applicable"
    assert scores["runtime_js_behavior"] == "unverified (static HTMLParser cannot execute JavaScript; use browser check)"
    path.write_text('<!-- /Users/tester/note -->\n<script>// /home/other/private\n</script>\n'
                    '<script src="https://cdn.example/x.js"></script><link href="//example.com/theme.css">'
                    '<style>@import url(https://cdn.example/y.css); strong { transition: color 1s; }</style>', encoding="utf-8")
    scores = html.grade_html(path)
    checks = scores["deliverable_integrity"]
    assert checks["html_comments"]["evidence"]["lines"] == [1]
    assert checks["local_home_paths"]["evidence"]["lines"] == [1, 2]
    assert checks["reduced_motion"]["status"] == "unverified"
    assets = checks["offline_self_containment"]
    assert assets["status"] == "fail" and assets["evidence"]["external_css_urls"] == 1
    assert {hit["element"] for hit in assets["evidence"]["external_asset_elements"]} == {"script[src]", "link[href]"}
    assert scores["runtime_js_behavior"].startswith("unverified")


@pytest.mark.parametrize(("source", "status", "indicators"), [
    pytest.param("<style>p { transition: none; }</style>", "not applicable", set(), id="transition-none"),
    pytest.param('<p style="animation: NONE !important">Still</p>', "not applicable", set(), id="animation-none"),
    pytest.param("<style>p { transition: 0s; }</style>", "not applicable", set(), id="pure-zero-duration"),
    pytest.param("<style>p { transition: opacity 0s; }</style>", "unverified", {"static_motion_declaration"},
                 id="zero-duration-shorthand"),
    pytest.param("<style>p { transition: opacity 1s; }</style>"
                 "<script>matchMedia('(prefers-reduced-motion: reduce)')</script>", "unverified",
                 {"static_motion_declaration", "script_present"}, id="match-media"),
    pytest.param("<script>matchMedia('(prefers-reduced-' + 'motion: reduce)')</script>", "unverified",
                 {"script_present"}, id="dynamic-js-only"),
    pytest.param('<link rel="alternate StyleSheet" href="theme.css">', "unverified",
                 {"local_stylesheet_present"}, id="local-stylesheet"),
    pytest.param('<link rel="icon" href="icon.svg">', "not applicable", set(), id="non-stylesheet-link"),
    pytest.param('<svg><circle r="5"><animate attributeName="r" from="5" to="10" dur="1s"/></circle></svg>',
                 "unverified", {"native_motion_element_present"}, id="svg-smil-motion"),
    pytest.param("<style>p { transition: none; animation: move 2s; }</style>"
                 "<p>prefers-reduced-motion</p>", "unverified", {"static_motion_declaration"}, id="no-motion-query"),
    pytest.param("<style>p { transition: opacity 1s; }"
                 "@media (prefers-reduced-motion) {p {transition: none;}}</style>", "unverified",
                 {"static_motion_declaration", "static_reduced_motion_query"}, id="boolean-query"),
    pytest.param("<style>p { transition: opacity 1s; }"
                 "@media (prefers-reduced-motion: reduce) {p {color: red;}}</style>", "unverified",
                 {"static_motion_declaration", "static_reduced_motion_query"}, id="unrelated-override"),
])
def test_html_reduced_motion_reports_indicators_not_runtime_verdicts(tmp_path, runner, source, status, indicators):
    report = runner._grader("html").grade_html(put(tmp_path / "page.html", source))
    reduced = report[runner.graders.INTEGRITY]["reduced_motion"]
    assert reduced["status"] == status
    assert {k for k, v in reduced["evidence"].items() if v is True} == indicators
    if status == "unverified":
        assert "browser" in reduced["evidence"]["note"]


def test_noncanonical_numeric_tsv_is_penalized_only_in_convey_compliance(tmp_path, runner):
    figure = runner._grader("figure")
    stem = tmp_path / "out"
    for ext in ("pdf", "eps", "png"):
        shutil.copyfile(ROOT / f"examples/figure/figure1.{ext}", stem.with_suffix(f".{ext}"))
    put(stem.with_suffix(".tsv"), 'dataset\tresponse_pct\nA\t1.25\nB\t2.5\n')
    scores = figure.grade_figure(stem, declared_panels=("A", "B", "C"))
    assert_schema(scores)
    assert scores["universal_scientific_correctness"]["source_data_inventory"]["status"] == "pass"
    assert scores["universal_scientific_correctness"]["claim_fidelity"]["status"] == "unverified"
    assert scores["deliverable_integrity"]["tsv"]["status"] == "pass"
    assert scores["convey_specific_compliance"]["canonical_tsv_and_declared_panels"]["status"] == "fail"
    assert not any(check["status"] == "fail" for category in CATEGORIES - {"convey_specific_compliance"}
                   for check in scores[category].values())


def test_figure_without_pymupdf_is_unverified_not_a_failure(tmp_path, runner, monkeypatch):
    figure = runner._grader("figure")
    monkeypatch.setitem(sys.modules, "pymupdf", None)
    report = figure.grade_figure(ROOT / "examples/figure/figure1", declared_panels=("A", "B", "C"))
    checks = report[runner.graders.INTEGRITY]
    assert checks["pdf"] == {"status": "unverified", "evidence": "PyMuPDF unavailable; structural PDF check only"}
    assert checks["png"]["status"] == "unverified"
    assert not runner.graders.has_failures(report)
    proc = cli("--grade-examples", "--out", tmp_path, no_site=True)
    assert proc.returncode == 0, proc.stderr
    assert load(tmp_path / "report.json")["results"]["figure/figure1"]["deliverable_integrity"]["pdf"]["status"] == "unverified"


def test_figure_verifier_import_failure_leaves_independent_checks_available(runner, monkeypatch):
    figure = runner._grader("figure")

    def missing_dependency(*args):
        raise ImportError("optional dependency absent")

    monkeypatch.setattr(figure, "verifier", missing_dependency)
    report = figure.grade_figure(ROOT / "examples/figure/figure1", declared_panels=("A", "B", "C"))
    assert report[runner.graders.INTEGRITY]["pdf"]["status"] == "unverified"
    assert report[runner.graders.COMPLIANCE]["canonical_tsv_and_declared_panels"]["status"] == "unverified"
    assert report[runner.graders.INTEGRITY]["eps"]["status"] == "pass"
    assert report[runner.graders.UNIVERSAL]["source_data_inventory"]["status"] == "pass"
    assert not runner.graders.has_failures(report)


def test_manuscript_hygiene_and_comparison_separate(tmp_path, runner):
    manuscript = runner._grader("manuscript")
    before = put(tmp_path / "before.md", "# Results\n\nThe adjusted estimate was 3 points.\n")
    after = put(tmp_path / "after.md", "# Results\n\nIn this revision, we report the estimate.\n\nEstimate: 4 points.\n"
                "<!-- private staging -->\n\nData file: /home/tester/work/report.tsv\n")
    scores = manuscript.grade_manuscript(after, before=before)
    checks = scores["deliverable_integrity"]
    assert all(checks[key]["status"] == "fail" for key in ("html_comment", "local_path", "revision_narration"))
    diff = scores["universal_scientific_correctness"]["before_after_inventory"]
    assert diff["status"] == "unverified"
    assert diff["evidence"]["changes"]["numbers"] == {"removed": {"3": 1}, "added": {"4": 1}}
