# Convey v1 contracts

Each skill is an independently installable directory under `skills/`. The YAML `name` in its `SKILL.md` must match the directory name; `description` says what the skill owns and where not to use it (for example, `Not for …` or `Use convey-… instead for …`). Keep every runtime reference, script, and asset local to the skill directory. Do not use parent-directory references or depend on another skill's files. This document is a development contract, not a runtime include.

## Routing

| Requested output | Owner | Boundary |
|---|---|---|
| Static quantitative publication figure, its source data, or a legend for an existing publication figure | `convey-figure` | Owns the whole figure package and its publication legend (even when the legend is requested by itself). A Figure-1-style schematic-plus-data composite is assembled by this skill, with schematic panels drawn in Matplotlib for native PDF and EPS export. |
| Standalone diagram of a mechanism, experimental design, or conceptual model | `convey-illustration` | Editable vector by default. Does not take over the assembled publication figure or its legend. |
| Reader-facing HTML report, explainer, or data tool with interactive behavior | `convey-interactive` | Owns the interactive surface; a separate static paper figure is a separate `convey-figure` deliverable. A static plot does not become an interactive deliverable just by being shown on a web page. |
| Scientific argument, manuscript passage, figure references in prose, or reviewer response | `convey-manuscript` | Owns claims and prose around the figure, not the figure, its source data, or its legend. |

Route by the requested deliverable, not the domain or keywords. Use multiple skills when there are distinct deliverables; use the composite's owner when there is one assembled deliverable. Requests with no scientific communication deliverable need none of these skills.

Copy the heading and exactly these five lines verbatim into every `SKILL.md`:

## Stance
- Start with the claim and the audience.
- Preserve evidence, uncertainty, and the user's requested scope.
- Small edits stay small.
- Inspect rendered output in proportion to the change.
- Never fabricate data, citations, or results.

## Canonical Arc palette

This is the source of truth for `convey-figure` and `convey-illustration`; keep any local palette copies synchronized. Highlight a focal comparison only when the scientific claim calls for one; do not make color the only encoding of a distinction.

| Role | Hex |
|---|---|
| Focal blue | `#00589D`, `#0072B2` |
| Secondary teal-green | `#009E73`, `#066839` |
| Warm accent | `#D55E00`, `#FAA51A`, `#B85C56` |
| Muted baselines | `#969696`, `#BDBFC1`, `#D8D9DA` |
| Slate baseline | `#475569` (7.58:1 on white; passes 3:1 for graphical marks) |
| Cloud grey | `#CBD5E1` (1.48:1 on white; decorative volcano background, not a foreground comparison mark) |
| Sequential teal-to-navy ramp | `#99D8C9`, `#41AE76`, `#2B8CBE`, `#084081` |
| Pastel schematic container — sky | `#E8F2F8` |
| Pastel schematic container — sage | `#EDF5EF` |
| Pastel schematic container — lilac | `#F3ECF5` |
| Pastel schematic container — peach | `#FCEFE9` |
| Pastel schematic container — neutral grey | `#EFF0F0` |
| Primary ink | `#231F20` |
| Connector grey | `#929497` |

## Publication figure package

Deliver matching `<stem>.pdf`, `<stem>.eps`, and `<stem>.tsv` files; `<stem>.png` is an optional preview. Supply a legend with a bold takeaway lead-in (`Figure N | Takeaway.`) and panel-by-panel definitions of encodings, units, sample sizes, tests, uncertainty, reference lines, and abbreviations where applicable. Re-export the affected package even for a one-label edit; do not restyle it without a request.

The source data is a single UTF-8, long/tidy TSV, written from the values used to construct the figure rather than recovered from pixels. Use this exact ordered header (separated by tabs): `panel, series, record, item, quantity, value, unit, note`.

| Column | Meaning |
|---|---|
| `panel` | Display panel ID, matching the figure. |
| `series` | Dataset, group, or mark series within the panel. |
| `record` | One of `observation`, `summary`, `interval`, `reference`, `annotation`, `stat`, `cell`, `schematic`, `input`. |
| `item` | Stable identifier joining quantities for the same mark, e.g. dataset ID or heatmap coordinate. |
| `quantity` | One of `x`, `y`, `mean`, `median`, `sd`, `se`, `ci_low`, `ci_high`, `iqr_low`, `iqr_high`, `n`, `p_value`, `effect_size`, `reference`, `cell`, `annotation`, `none`. |
| `value` | Numeric value as presented, or literal `NA` as specified below. |
| `unit` | Published unit or empty when not applicable. |
| `note` | Optional context unless required below; include definitions for quantities that would otherwise be ambiguous. |

- Carry one quantity per row. Include the plotted numbers, including summaries, interval endpoints, reference lines, displayed tests and numerical annotations where applicable. Text-only annotation can be explained in the legend or `note`; do not put prose in `value`.
- Each `(panel, series)` with `summary` rows has a companion `quantity=n` row. If sample sizes vary by item, record them for the relevant items.
- Explicit missing value: literal `value=NA` with `note=missing`, never zero, an empty value, or an imputed point shown as observed. Conceptual panel: add an explicit row with `record=schematic`, `quantity=none`, `value=NA`, `note=no numerical values`.
- Use `record="input"` for provenance values not drawn, such as raw scores used to compute plotted differences. Record the plotted differences separately; input rows do not count toward mark coverage.
- `--validate <stem> --panels A,B` checks that each declared panel is present. With no `--panels`, report `panel_completeness: unverified` rather than inferring completeness from TSV content.
- Bind live Matplotlib artists to TSV record keys with `FigureBindings` and pass `bindings=...` to `export_figure()`. The report includes `mark_to_record_status` and `mark_to_record` coverage details (expected and checked records, unbound records and artists, unsupported bindings, and sample counts). `strict=True` requires complete coverage; confirmed mismatches abort export even without strict mode. `--validate` on saved files cannot establish live mark fidelity: coverage is unverified and `--strict` refuses file-only certification.
- Embed TrueType fonts in PDF rather than relying on unembedded PDF base-14 fonts; use Matplotlib Type 42 export settings and inspect the embedded font data. Inspect the rendered PDF. EPS structural validation does not establish visual equivalence. When Ghostscript and PyMuPDF are available, the exporter compares EPS and PDF renders and reports visual status and metrics; otherwise report EPS visual verification as untested. Use `--require-eps-visual` (or `require_eps_visual=True` in Python) to require the comparison.

### EPS transparency

Default to opaque artwork and use `tint()` for opaque pastels. Reject partial transparency (`0 < alpha < 1`) on the ordinary EPS path. Allow `alpha == 0` for unpainted fills and strokes (`facecolor='none'`, `edgecolor='none'`). If partial transparency is scientifically essential, deliver a PDF with alpha plus an opaque EPS equivalent, or an EPS with the affected whole axes rasterized together and clearly disclosed as rasterized. Do not rasterize just the translucent artist over a vector backdrop: that does not preserve compositing against that backdrop.

## Installer

- A stdlib-only installer manages individual skill entries, not the host discovery root itself. Default `--link` creates per-skill symlinks to this resolved checkout. `--copy` copies standalone skill directories and writes a `.convey-managed` JSON marker containing `source_repo` (the resolved checkout path), `skill`, and `mode` (`copy`); record the commit when available.
- `--target` is repeatable: `agents` (default, `~/.agents/skills`), `claude` (`~/.claude/skills`), `gemini` (`~/.gemini/config/skills`), or `all` (the three roots). Deduplicate roots; support repeatable `--dir` for custom roots and `--home` for an alternate home.
- Refuse foreign files, symlinks, or directories at selected skill paths and leave unrelated entries alone. Repeating an already satisfied install is safe. `--dry-run` is nonmutating; `--check` checks every selected root and skill, not host runtime invocation.
- `--uninstall` removes only links resolving to the corresponding skill in **this checkout** and copies whose marker matches **both** the skill and this resolved `source_repo`. Refuse foreign or unknown ownership; a matching name alone does not authorize removal.
- No `brood-lord` dependency. A link depends on the checkout staying in place; use a copy when that is not practical.
