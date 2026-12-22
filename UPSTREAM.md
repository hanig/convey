# Upstream design sources

This ledger records what Convey adapted from pinned upstream revisions and empirical design references, and what it left out. The skill implementations are local; no upstream executables, source trees, or example assets are vendored. The listed guidance includes adaptations, not a wholesale import. See [third-party notices](THIRD_PARTY.md) for license and notice files.

## K-Dense-AI/scientific-agent-skills

Revision [`c21d13b3cc2894680229ba9959a53281acb9200e`](https://github.com/K-Dense-AI/scientific-agent-skills/tree/c21d13b3cc2894680229ba9959a53281acb9200e), MIT (Copyright © 2025 K-Dense Inc.).

| Inspected skill | Shipped adaptation | Not adopted |
|---|---|---|
| `scientific-visualization` | [Encoding guidance](skills/convey-figure/references/encodings.md) on honest axes, units, uncertainty, sample size, missingness and non-color cues. The [figure skill](skills/convey-figure/SKILL.md) separates observations and summaries in the source table; the local Matplotlib exporter implements Convey's own PDF/EPS/TSV contract, embedded fonts and EPS alpha checks. | Upstream CLI suite, Plotly/Kaleido/Chrome rendering setup, publisher database and automatic citation prompts. |
| `scientific-schematics` | [Illustration workflow and spec](skills/convey-illustration/references/diagram-spec-and-checklist.md) for enumerating entities and edges, checking labels and endpoints, separating specified from hypothetical edges, and inspecting a rendered proof. Convey uses editable SVG by default. | Paid provider dependency, prescribed generation and reviewer models, and automatic image generation/review loop. |
| `scientific-writing` | [Manuscript skill](skills/convey-manuscript/SKILL.md) and [fidelity/rebuttal reference](skills/convey-manuscript/references/fidelity-and-rebuttals.md): traceable claims, uncertainty and nulls, distinction between confirmatory, exploratory and descriptive work, association vs. causation, numerical reconciliation and a point-by-point evidence check. | Manuscript manifests, upstream automation and mandatory reporting-guideline workflows for generic or small edits. Convey asks about missing details rather than filling in boilerplate. |

## anthropics/skills

Revision [`e4bb5d960d87126ff3b3a8af1a104b7db67560ba`](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/frontend-design), Apache-2.0 **for `skills/frontend-design` only**. Other components are outside this audit and may carry different terms.

- **Shipped:** [Convey Interactive](skills/convey-interactive/SKILL.md) adapts deliberate palette and typography, grounding layout in the real material and audience, and planning and critiquing the rendered page in context. Its [craft floor](skills/convey-interactive/references/craft-floor.md) adapts the warnings against generic cards, decorative chrome, gratuitous motion and vague UI copy for evidence-first interfaces.
- **Not adopted:** The design-studio roleplay, a default hero or reveal, or a mandate to take aesthetic risks. Convey defaults to preserving the existing design for small edits and to a self-contained HTML file for new prototypes.

## pbakaus/impeccable

Revision [`2fc5e1459efbbf06d92c7306517c286bf12490cf`](https://github.com/pbakaus/impeccable/tree/2fc5e1459efbbf06d92c7306517c286bf12490cf), Apache-2.0 for the consulted design guidance (Copyright © 2025 Paul Bakaus).

- **Shipped:** [Convey Interactive](skills/convey-interactive/SKILL.md) adapts upstream's Read, Operate, Persuade and Experience modes, combining the last two for scientific surfaces. It retains “Refinement preserves; redesign replaces.” The local [craft floor](skills/convey-interactive/references/craft-floor.md) adapts selected checks for contrast, focus, states and rendered inspection; it adds scientific provenance and exact-value checks.
- **Not adopted:** Command suite, launcher or binary, automatic UI hooks, `PRODUCT.md`/`DESIGN.md` manifests, browser extension, or native mobile guidance. The preserved upstream NOTICE describes components Convey does not ship.

## alstonlo/camera-ready

Revision [`e621df78e360098cf7175b155de732a757b997fb`](https://github.com/alstonlo/camera-ready/tree/e621df78e360098cf7175b155de732a757b997fb), MIT (Copyright © 2026 Alston Lo).

- **Shipped:** [Convey Manuscript](skills/convey-manuscript/SKILL.md) and its [fidelity and rebuttals reference](skills/convey-manuscript/references/fidelity-and-rebuttals.md) adapt the verb ladder, claim parity across sections and anti-underclaiming; claim before number and the skim test; spine-based length cuts; revision narration restricted to rebuttals and change logs; and before/after invariant checks with an opt-in fresh-reader check.
- **Not adopted:** The 94 KB compiled `guide.md`; deslopping and prose-style rules that would override personal voice skills; CS/math theorem and proof conventions; `.camera-ready/*.notes.md` state files; default permission to reorder paragraphs.

## Arc Institute preprint survey

Empirical reference, not vendored material. The planning survey inspected 20 preprints locally: eight rendered Figure 1/2 pages and vector/font extraction across the corpus, including STATE (Adduri), Evo 2 (Brixi), STACK (Dong), LEAF-1 (Heydari), eclair CLIP (Karimzadeh), and the tRNA CRISPRi study (Chen). Convey's original figure guidance and the [illustration spec](skills/convey-illustration/references/diagram-spec-and-checklist.md) applied observations about narrative panel order, pastel schematic containers, focal-vs-baseline hierarchy, fine strokes, sans-serif labels and bold legend lead-ins. The [original Arc palette](docs/contracts.md#canonical-arc-palette) is a v1 design choice, not a record of every observed color. No preprint artwork, text, data, or font files were copied; this entry grants no license to those materials.

## Evo 2 / Nature-grade figure design survey

Empirical design reference for the [v1.6 figure rulebook](skills/convey-figure/references/arc-style.md). The supplied survey examined high-resolution crops of 152 panels across 17 figures in Brixi, G. et al., “Genome modelling and design across all domains of life with Evo 2,” *Nature* **652**, 1349 (2026), [doi:10.1038/s41586-026-10176-5](https://doi.org/10.1038/s41586-026-10176-5). Convey translates the observations into local rules for color identity, typography, chart forms, panel composition, and narrative review. No third-party code, figure artwork, or survey assets are vendored.
