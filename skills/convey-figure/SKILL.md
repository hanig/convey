---
name: convey-figure
description: >-
  Designs quantitative publication figures and legends, composes multiple panels
  (including Matplotlib schematic panels), and exports PDF, EPS, and source-data TSV.
  Not for standalone diagrams (convey-illustration), interactive HTML
  (convey-interactive), or manuscript and reviewer-response prose (convey-manuscript).
---

# Publication figures

## Stance
- Start with the claim and the audience.
- Preserve evidence, uncertainty, and the user's requested scope.
- Small edits stay small.
- Inspect rendered output in proportion to the change.
- Never fabricate data, citations, or results.

## Make the comparison readable

1. Write the claim before choosing panels. Select the comparisons, baselines,
   denominators, and uncertainty needed to judge it. Show relevant contrary or
   null results; don't let panel selection or axis limits hide them.
2. Default to [Arc style](references/arc-style.md). Highlight the focal method
   only when the claim calls for a focal comparison; otherwise use categorical
   hues of comparable emphasis. Apply the [encoding checks](references/encodings.md)
   before styling.
3. Give each panel a job. Align comparable axes, scales, and category order;
   arrange panels in reading order with bold letters flush top-left. When the
   figure needs a setup schematic, draw panel A in Matplotlib so it composes
   natively with the data panels in both PDF and EPS.
4. Start the legend **Figure N | Takeaway.** Then define each panel's marks,
   encodings, and units, and name the sample size (`n` and its unit of
   replication), tests, uncertainty, reference lines, and abbreviations where
   applicable. A legend-only request doesn't require redesigning the figure.

## Default plot forms

Use these defaults when the evidence, accessibility, and user direction allow:

- **Benchmark or method comparison:** Cleveland lollipop (dot-and-whisker), not heavy bars. Use a light stem from a meaningful baseline, mean dot with 95% CI, focal blue and slate baselines, and right-aligned numeric labels. Disclose dataset-level exceptions.
- **Group distributions and replicates:** open strip of hollow or pastel-filled outlined observations, with an offset mean dot and thick 95% CI bar. Reserve boxes or violins for claims about distribution shape.
- **Ordered scaling, capacity, or dose-response:** use the sequential teal-to-navy ramp with direct end-of-curve labels instead of a detached legend.
- **Differential or screen discovery:** Arc volcano with a muted background cloud, blue down and orange up hits with white halos, dashed effect and FDR thresholds, and non-overlapping leader-line callouts for top hits.

Use only supported estimates, intervals, and thresholds; see [Arc style](references/arc-style.md#plot-archetypes) for colors and layout details.
See [extended archetype recipes](references/arc-style.md#extended-archetype-recipes) for single-cell, survival, sensitivity, locus/motif, and matrix/pseudotime panels.

## Export and inspect

- Use [arc_style.py](scripts/arc_style.py) and [export_figure.py](scripts/export_figure.py).
  With the skill's `scripts/` on the Python import path, build the figure inside
  `arc_style_context()` and call `export_figure(fig, stem, rows, declared_panels)`.
  Deliver matching PDF, EPS, and UTF-8 TSV plus the PNG preview by default.
  Build `rows` from the same values as the figure, not pixels. See the export
  script's docstring for the schema and `python scripts/export_figure.py --validate
  <stem> --panels A,B` for checking an existing package.
- Default to opaque colors and use `tint()` for opaque pastels. If transparency
  is scientifically essential, deliver a PDF with alpha plus an opaque EPS
  equivalent, or rasterize the affected whole axes together in EPS and disclose
  that clearly. Never rasterize only the translucent artist over a vector
  backdrop. The standard exporter rejects partial alpha but allows unpainted
  fills and strokes. For raster layers, flatten image alpha against the intended
  backdrop rather than assuming EPS will preserve the mask.
- Inspect the **rendered PDF PNG** at delivery size: check panel bounds, labels,
  units, marks, and text legibility. Use PyMuPDF for PDF rendering and font
  verification, or inspect a PNG rendered from the PDF by another verified
  renderer. EPS structure is not visual equivalence: report EPS visual status
  as **untested** unless you rendered and inspected the EPS with a working renderer.
- For a small relabel or tweak, preserve the design, scales, and untouched
  content. Re-export the affected package and inspect the changed area in context.
