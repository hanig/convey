# Upstream design sources

These are the revisions inspected for the v1 design. The lists below describe **planned** adaptations and exclusions, not claims about shipped implementation. See [Third-party notices](THIRD_PARTY.md) for license texts and upstream notices. Reconcile this ledger against the implemented skills at v1 handoff.

## K-Dense-AI/scientific-agent-skills

Revision [`c21d13b3cc2894680229ba9959a53281acb9200e`](https://github.com/K-Dense-AI/scientific-agent-skills/tree/c21d13b3cc2894680229ba9959a53281acb9200e), MIT (Copyright © 2025 K-Dense Inc.).

| Inspected skill | Adapt into Convey | Leave out |
|---|---|---|
| `scientific-visualization` | Separate observations, transformations, and presented values. Choose honest baselines and encodings; name uncertainties and sample sizes, mark missingness, and verify readability without color. Use native vector export with embedded fonts and explicit EPS transparency limits. | CLI suite, bundled Plotly/Kaleido/Chrome setup, publisher database, and citation prompts unrelated to the figure's evidence. |
| `scientific-schematics` | Specify entities, counts, edges, and layout before drawing; check spelling, arrow endpoints, uncertainty, and print-size readability; distinguish vector from raster elements. | Required paid provider, hard-coded image/reviewer models, and the image generation/review loop. |
| `scientific-writing` | Require traceable claims, distinguish exploratory and confirmatory findings and association from causation, keep nulls visible, and reconcile prose/tables before rebuttals. | Manifest/CLI ceremony for small edits and clinical trial reporting boilerplate for other study types. |

## anthropics/skills

Revision [`e4bb5d960d87126ff3b3a8af1a104b7db67560ba`](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/frontend-design), Apache-2.0 **for `skills/frontend-design`**. Other repository components are outside this review and may carry different terms.

- **Adapt:** Ground design in the actual material, audience, and task. Choose typography, measure, palette, and hierarchy deliberately, then review in context. Avoid ornamental structure, generic cards, and gratuitous motion; use plain UI copy and meaningful states.
- **Leave out:** Design-studio framing or theatrical treatments where they detract from scientific legibility or an existing design.

## pbakaus/impeccable

Revision [`2fc5e1459efbbf06d92c7306517c286bf12490cf`](https://github.com/pbakaus/impeccable/tree/2fc5e1459efbbf06d92c7306517c286bf12490cf), Apache-2.0 for the consulted design guidance (Copyright © 2025 Paul Bakaus; see the upstream component notices).

- **Adapt:** Read / Operate / Persuade surface modes for scientific use, the distinction between refinement and redesign, a compact craft floor (contrast, focus, loading/empty/error states, restrained decoration), and rendered inspection.
- **Leave out:** Command suite, binary, UI hooks, product/design manifests, browser extension, and native mobile guides.

## Arc Institute preprint survey

Empirical reference, not vendored material. The planning survey inspected 20 preprints locally: eight rendered Figure 1/2 pages and vector/font extraction across the corpus, including STATE (Adduri), Evo 2 (Brixi), STACK (Dong), LEAF-1 (Heydari), eclair CLIP (Karimzadeh), and the tRNA CRISPRi study (Chen). Observations cover narrative panel order, pastel schematic containers, focal-vs-baseline hierarchy, fine strokes, sans-serif labels, and bold legend lead-ins. The shared [canonical palette](docs/contracts.md#canonical-arc-palette) records the v1 design choice, not every observed color. No preprint artwork, figures, text, underlying data, or fonts were copied; this entry grants no license to preprint material.
