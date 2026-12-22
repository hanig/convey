# Convey

Four standalone agent skills for communicating scientific ideas and evidence. Pick the skill by **what you want delivered**, not by the subject matter.

| Skill | Use it for |
|---|---|
| [`convey-figure`](skills/convey-figure/SKILL.md) | Static quantitative publication figures, source data, and legends, including legend-only requests. Owns a single assembled Figure 1 even if one panel is a schematic. |
| [`convey-illustration`](skills/convey-illustration/SKILL.md) | Standalone, editable vector diagrams of a mechanism, workflow, or conceptual model. |
| [`convey-interactive`](skills/convey-interactive/SKILL.md) | HTML explainers, reports, and data explorers where readers operate controls or change the view. |
| [`convey-manuscript`](skills/convey-manuscript/SKILL.md) | Scientific arguments, manuscript prose, and reviewer responses. Checks figure references in prose but does not edit the figure or its legend. |

Use more than one skill for separate deliverables, such as an HTML explorer and a Discussion paragraph. See the [routing and output contracts](docs/contracts.md) and [four synthetic examples](examples/).

## Install

Run from a checkout you intend to keep. The installer uses Python's standard library and does not change agent settings.

```sh
python3 install.py --dry-run --target agents --target claude
python3 install.py --link    --target agents --target claude
python3 install.py --check   --target agents --target claude
```

`agents` is `~/.agents/skills` and `claude` is `~/.claude/skills`. Use `--dir /path/to/skills` for a custom discovery root, and `--only convey-figure` to select an individual skill. `--check` verifies files on disk; it does not run the agent.

- Use `--copy` instead of `--link` if the host cannot follow symlinks or the checkout must move. Copies are snapshots; uninstall and reinstall to update or switch modes.
- To remove this installation, run `python3 install.py --uninstall --target agents --target claude` from the same checkout. The installer refuses to overwrite or uninstall foreign entries.

Manual fallback, from the checkout root (set `root` to the actual host skill directory):

```sh
root="$HOME/.agents/skills"
mkdir -p "$root"
for skill in "$(pwd -P)"/skills/convey-*; do
  dest="$root/${skill##*/}"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    printf 'Skipping existing entry: %s\n' "$dest" >&2
  else
    ln -s "$skill" "$dest"
  fi
done
```

Start a fresh agent session after installing. A host that scans the chosen root discovers the four `SKILL.md` descriptions and can load each skill independently. `brood-lord` or another agent can use the same host discovery or open a `SKILL.md` explicitly; Convey does not depend on `brood-lord` or require any changes to it. See [live verification](docs/verification.md) for which hosts were actually tested.

## Figure and manuscript outputs

- **Figures:** Deliver matching vector PDF, EPS, and UTF-8 source-data TSV from the actual plotted values, plus a bold-titled, panel-by-panel legend and a PNG preview by default. Use `FigureBindings` with the [Matplotlib exporter](skills/convey-figure/scripts/export_figure.py) for live mark-to-record checks. PyMuPDF renders the PDF preview and checks embedded fonts; Ghostscript plus PyMuPDF enable an optional EPS–PDF visual check. The [example figure](examples/figure/) passed package validation; its EPS appearance was not verified.
- **v1.6 figure defaults:** The [Nature-grade rulebook](skills/convey-figure/references/arc-style.md) covers color identity, closed axes, a 7/6/5 pt type ladder, lowercase panel letters, and a data-first Figure 1. Use the 16 public figure tools (13 style helpers, `FigureBindings`, collision checking, and export). The [§11 layout check](skills/convey-figure/references/arc-style.md#11-render-verify-then-deliver) verifies label collisions and clipping; pair it with inspection of the rendered proof.
- **Manuscripts:** Use [verify_manuscript.py](skills/convey-manuscript/scripts/verify_manuscript.py) for delivered-source hygiene, cosmetic visible-text diffs, and advisory before/after inventory checks.
- **Voice:** For user-voice requests, `convey-manuscript` can compose with locally discovered `my-writing-style` and/or `humanize`; otherwise it uses neutral scientific prose. Private samples are not bundled. `python3 -m pytest tests/test_no_private_leak.py -v` checks exact 10-word overlap with locally available personal skill text, including extractable text in example and eval PDFs. The real scan skips if there are no local samples; it does not detect paraphrases, image text, or leakage in Git history.

## What was measured

In the [paired synthetic evaluation](eval/report.md), both arms met all four briefs. Forced skill context improved canonical figure packaging and the diagram key, with no overall winner: the baseline was stronger in some comparisons and replicate displays, numerical fidelity was mostly tied, and the treated rebuttal retained internal editing comments in its Markdown. All three skill-only small edits preserved scope. This was one case per arm per task, not a general performance estimate.

Separate [live host tests](docs/verification.md) used v1: Lor scored 12/12 on routing and completed 4/4 unaided end-to-end tasks; Claude Code and Codex CLI each scored 11/12 on routing and passed 4/4 skill-body probes; OpenCode passed 1/1 figure smoke probe. Cursor Agent was blocked; Gemini CLI, Antigravity, and `pi` were untested. The v1.1–v1.5 changes have not been re-benchmarked in a paired A/B.

See [Upstream design sources](UPSTREAM.md), [third-party notices](THIRD_PARTY.md), and [preserved license texts](LICENSES/) for provenance and redistribution notices.
