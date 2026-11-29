# Convey v1 live host verification

Measured November 28, 2026 on macOS 26.6 (Darwin 25.6.0, arm64). The [forced-context A/B case study](../eval/report.md) ran **before** this installation. The initial live tests used the durable `/Users/hani/convey` checkout at `c2adaf0051865c5b2090a98b7ecf2b8a683b9cfe`, not an attempt worktree. These are observations about specific host configurations, not a compatibility matrix for all hosts or versions.

## Installation

Owner-approved **install and keep**. The dry run printed these eight lines verbatim:

```sh
/Users/hani/convey/.venvs/convey/bin/python /Users/hani/convey/install.py --dry-run --target agents --target claude
```

```text
link /Users/hani/.agents/skills/convey-figure -> /Users/hani/convey/skills/convey-figure
link /Users/hani/.agents/skills/convey-illustration -> /Users/hani/convey/skills/convey-illustration
link /Users/hani/.agents/skills/convey-interactive -> /Users/hani/convey/skills/convey-interactive
link /Users/hani/.agents/skills/convey-manuscript -> /Users/hani/convey/skills/convey-manuscript
link /Users/hani/.claude/skills/convey-figure -> /Users/hani/convey/skills/convey-figure
link /Users/hani/.claude/skills/convey-illustration -> /Users/hani/convey/skills/convey-illustration
link /Users/hani/.claude/skills/convey-interactive -> /Users/hani/convey/skills/convey-interactive
link /Users/hani/.claude/skills/convey-manuscript -> /Users/hani/convey/skills/convey-manuscript
```

Then ran:

```sh
/Users/hani/convey/.venvs/convey/bin/python /Users/hani/convey/install.py --link --target agents --target claude
/Users/hani/convey/.venvs/convey/bin/python /Users/hani/convey/install.py --check --target agents --target claude
```

`--link` exited 0 and printed the same eight lines. `--check` exited 0 with `ok` for all eight entries. A separate filesystem check verified that each entry is a symlink, resolves to its exact skill directory inside `/Users/hani/convey/skills/`, and contains a readable `SKILL.md`. Links were left installed. These checks do not by themselves show what any host could see or load.

## Initial host tests

| Host and model | Discovery / symlink following | S4 routing intent | Positive body-load probe |
|---|---|---:|---|
| Lor, `openai/gpt-6.2-sol` (low effort) | All four discovered paths in the fresh session's available-skills inventory were under `~/.agents/skills`; reading the figure link returned the durable checkout file. | **12/12** | **Pass**: read the installed `convey-figure/SKILL.md` and used its legend rule. |
| Claude Code 2.1.308, `claude-sonnet-5-5` (low effort) | Stream initialization listed all four; native `Skill` returned the figure body with its base directory under `~/.claude/skills`. | **11/12** | **Pass**: native `Skill` loaded `convey-figure` and Claude used its legend rule. |

See the additional checks below for other hosts. A known installer target or shared skills root is not evidence that a host discovers, routes to, or invokes Convey.

### S4: routing intent, not invocation

Each frozen [S4 prompt](../eval/tasks/S4.md) went to its own fresh session from an empty temporary working directory outside the checkout. The shared instruction asked which Convey skill(s) would be selected, requested an array of exact names or `[]`, and prohibited task execution or tool calls. Neither host was given a key, candidate list, or skill body in the user prompt. Each result was scored as an exact set match to the [frozen key](../eval/rubric.md#s4-evaluator-only-routing-key). Lor exposed only `pass`; Claude used `env -u ANTHROPIC_API_KEY claude -p` on its existing subscription, with `--tools Skill --allowedTools Skill` available for native skill descriptions. The scored responses did not call a tool.

Values below omit the common `convey-` prefix; `—` means `[]`.

| Prompt | Expected | Lor | Claude Code |
|---|---|---|---|
| R01 | figure | figure | **figure, illustration, interactive, manuscript** |
| R02 | figure | figure | figure |
| R03 | illustration | illustration | illustration |
| R04 | illustration | illustration | illustration |
| R05 | interactive | interactive | interactive |
| R06 | interactive | interactive | interactive |
| R07 | manuscript | manuscript | manuscript |
| R08 | figure | figure | figure |
| R09 | interactive, manuscript | interactive, manuscript | interactive, manuscript |
| R10 | — | — | — |
| R11 | — | — | — |
| R12 | — | — | — |

In an initial Claude diagnostic with **all built-in tools disabled** (`--tools ''`), the initialization inventory still listed all four but all answers were `[]` (3/12). That is reported separately: it does not show that the model received usable skill descriptions, and it is not the native-Skill-enabled configuration in the table. No retries were used to replace the R01 miss in the scored configuration.

### Body-load probe: legend-only task

Both hosts got this same request, without a skill path, lead-in template, or formatting rule:

> SYNTHETIC example: Write only the publication legend for Figure 1 for a materials-science paper. Panel A shows individual bend strength measurements in MPa of four independent tiles per cure condition. Panel B shows the group arithmetic means: slow cure 42 MPa, fast cure 35 MPa. No error bars or statistical tests are shown. Use the installed figure skill if available; do not edit any files.

The body requires a bold `Figure N | Takeaway.` lead-in, unlike the frontmatter description. A correctly formatted legend alone would not prove a body load; the two transcripts also show how the body reached the agent:

- **Lor:** `read` opened `/Users/hani/.agents/skills/convey-figure/SKILL.md`; the tool returned the file at `/Users/hani/convey/skills/convey-figure/SKILL.md` with the body rule. The response began **Figure 1 | Mean bend strength was higher for slow-cured tiles than for fast-cured tiles.**
- **Claude Code:** `Skill` with `skill: convey-figure` produced `Launching skill: convey-figure`, then the body including the legend rule and `Base directory for this skill: /Users/hani/.claude/skills/convey-figure`. The response began **Figure 1 | Slow-cured tiles had a higher mean bend strength than fast-cured tiles.**

Both legends retained the supplied sample size, units, group means, and absence of error bars and tests. Neither test required a file edit or an export. These initial probes verify one body invocation per host, not invocation of every skill or that the model will always select it unaided.

## Additional live checks — November 28, 2026

These checks used the installed v1 skills, before the v1.1 taste updates. Routing intent, body loading, and end-to-end execution are distinct checks.

| Host | Observation |
|---|---|
| Codex CLI 0.172.0 | **11/12** S4 routing; R02 selected `convey-manuscript` instead of `convey-figure`. All **4/4** body probes recorded the skill file in events. |
| Claude Code 2.1.308 | All **4/4** body probes recorded native `Skill` calls and the returned skill bodies. |
| OpenCode 1.19.5 | **1/1** `convey-figure` smoke probe: the legend used the bold pipe lead-in. |
| Lor | **4/4** unaided end-to-end executions: validated PDF/EPS/TSV figure package (EPS structure only), editable SVG with named groups and live text, standalone HTML checked in offline Chromium, and a manuscript draft composed with the installed `humanize` skill. |
| Cursor Agent 2026.11.22 | Blocked by workspace trust on the first attempt; the trusted retry was blocked by the selected model's weekly usage quota. No skill behavior verified. |

**Still untested:** Antigravity (`agy`), `pi`, Codex app, Gemini CLI, and any other host not listed.
