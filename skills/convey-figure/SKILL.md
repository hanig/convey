---
name: convey-figure
description: >-
  Designs quantitative publication figures and legends, composes multiple panels
  (including Matplotlib schematic panels), and exports PDF, EPS, and source-data TSV.
  Not for standalone diagrams (convey-illustration), interactive HTML
  (convey-interactive), or manuscript and reviewer-response prose (convey-manuscript).
compatibility: Python >=3.10, Matplotlib >=3.10 (3.11+ recommended), PyMuPDF optional, Ghostscript optional
---

# Publication figures

## Stance
- Start with the claim and the audience.
- Preserve evidence, uncertainty, and the user's requested scope.
- Small edits stay small.
- Inspect rendered output in proportion to the change.
- Never fabricate data, citations, or results.

## Precedence and preservation

- **Precedence:** Explicit user instructions for this turn > existing host artifact, series shell, and brand/venue theme sampled from the target > Convey / Arc defaults (only when there's nothing to inherit).
- **Presentation-only by default:** On existing author-edited work, freeze wording, numbers, claims, citations, section order, and structure unless the user explicitly asks to rewrite, restructure, or redesign; change only what's authorized. If scope is ambiguous, take the narrower reading and state it in one line.
- **Separate suggestions:** List content or evidence issues separately as unapplied questions or suggestions; never silently edit frozen text.
- Inherit the host, brand, or series palette over Arc hues. Keep contrast and colorblind safety with lightness, pattern, and direct labels instead of importing off-brand hues. On a style pass, freeze source numbers, labels, and units.

## Make the comparison readable

1. Write the claim before choosing panels. Select the comparisons, baselines,
   denominators, and uncertainty needed to judge it. Show relevant contrary or
   null results; don't let panel selection or axis limits hide them.
2. Inherit the target style before falling back to [Arc style](references/arc-style.md).
   Highlight the focal method only for a focal comparison; otherwise use colors
   of comparable emphasis. Apply the [encoding checks](references/encodings.md)
   before styling.
3. Require a core claim you can state in one sentence for every panel. Prefer
   fewer, sharper panels; propose cuts to redundant panels instead of padding.
   In existing work, offer cuts; don't remove requested panels without approval.
   Align comparable axes, scales, and category order; use reading order and bold
   letters flush top-left. Draw any setup schematic in Matplotlib as panel A for
   native PDF and EPS composition.
4. Start the legend **Figure N | Takeaway.** Then define each panel's marks,
   encodings, and units, and name the sample size (`n` and its unit of
   replication), tests, uncertainty, reference lines, and abbreviations where
   applicable. A legend-only request doesn't require redesigning the figure.

## Variants / picker mode

- Opt-in only: offer variants when the user asks for options, variants, or a choice; otherwise deliver one finished design.
- Freeze source numbers, labels, units, `n`, and scientific meaning once in a single spec. Render every variant from it.
- Make 3–4 structurally distinct options by varying encoding, layout topology, or emphasis hierarchy, not just color.
  Include a lean option with the fewest panels needed to support the same claim.
- Give each option a short ID (`F1-A` to `F1-D`) and show them side by side in a contact sheet or HTML picker.
  Vary palette only if no host palette exists or the user asks.
- Render the chosen variant or named hybrid (e.g., `F2-B layout + F2-C palette`) from the frozen spec.
  Re-check rendered numbers, labels, units, and `n` against it.

## Default plot forms

Use these defaults when scope, evidence, and accessibility allow; adapt colors to the inherited palette:

- **Benchmark or method comparison:** Cleveland lollipop (dot-and-whisker), not heavy bars. Use a light stem from a meaningful baseline, mean dot with 95% CI, focal blue and slate baselines, and right-aligned numeric labels. Disclose dataset-level exceptions.
- **Group distributions and replicates:** open strip of hollow or pastel-filled outlined observations, with an offset mean dot and thick 95% CI bar. Reserve boxes or violins for claims about distribution shape.
- **Ordered scaling, capacity, or dose-response:** use the sequential teal-to-navy ramp with direct end-of-curve labels instead of a detached legend.
- **Differential or screen discovery:** Arc volcano with a muted background cloud, blue down and orange up hits with white halos, dashed effect and FDR thresholds, and non-overlapping leader-line callouts for top hits.

Use only supported estimates, intervals, and thresholds; see [Arc style](references/arc-style.md#plot-archetypes) for colors and layout details.
See [extended archetype recipes](references/arc-style.md#extended-archetype-recipes) for single-cell, survival, sensitivity, locus/motif, and matrix/pseudotime panels.

## Export and inspect

- With the skill's `scripts/` on the Python import path, build in the inherited
  style or use `arc_style_context()` from [arc_style.py](scripts/arc_style.py)
  for Arc defaults. Call `export_figure(fig, stem, rows, declared_panels)` from
  [export_figure.py](scripts/export_figure.py).
  Deliver matching PDF, EPS, and UTF-8 TSV plus the PNG preview by default.
  Build `rows` from the same values as the figure, not pixels. See the export
  script's docstring for the schema and `python scripts/export_figure.py --validate
  <stem> --panels A,B` for checking an existing package.
- Use `FigureBindings` with `strict=True` to require verified mark-to-record coverage; Ghostscript and PyMuPDF enable optional EPS–PDF visual diffing.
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
