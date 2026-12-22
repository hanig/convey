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
2. Apply the [encoding checks](references/encodings.md), then the inherited
   style or [Nature-grade defaults](references/arc-style.md). For a focal
   comparison, thread one accent (`#3B6FA0`) across the figure; use neutral grey
   for competitors (`#B8B8B8`–`#D0D0D0`, stepped from `#767676` for multiple
   baselines). Align comparable scales and category order. Use a closed box,
   outward ticks, no grid, and the 7/6/5 pt type ladder. Put bold lowercase
   `a b c` outside the top-left corners.
3. Use one message per figure. Figure 1 opens with full-scope hero data in
   `a` (axis-free for an embedding, with a cluster zoom for a hero scatter)
   and a small adjacent task schematic in `b`. Figures 2+ put the setup
   first. Draw schematic panels in Matplotlib for native PDF and EPS export.
   Propose cuts to redundant panels; never remove requested panels without approval.
4. Name every distinct mark on the figure. Use takeaway titles; key shared
   series once and use at most one upright goodness cue per row. Put context,
   not identity, in the caption. Start it **Figure N | Takeaway.**, then define each panel's
   encodings, units, `n` and replication unit, tests, uncertainty, references,
   and abbreviations as applicable. A legend-only request needs no redesign.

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

- **Group comparisons:** show mean bars with a jittered raw strip and no
  error bars, or a strip with a bold median tick for `n ≤ 40` per category.
  Never use filled bars on a log value axis. With one observation per category,
  use a lollipop. Distinguish missing from zero.
- **Distributions:** stack rather than overlay, with shared x limits.
- **Scaling, capacity, dose-response:** connect means with bold lines and
  show individual runs; direct-label the right endpoints.
- **Tables and tracks:** print values in small heatmaps; align genomic and
  paired prediction/observation tracks on the same coordinates.

Use estimates, intervals, and thresholds supported by the analysis. See the
[plot archetypes](references/arc-style.md#4-plot-archetypes) and [extended
recipes](references/arc-style.md#extended-archetype-recipes) for method,
clinical, genomic, single-cell, and matrix panels.

## Export and inspect

- With the skill's `scripts/` on the Python import path, build and export in
  the inherited style or inside `apply_nature_style()` from
  [arc_style.py](scripts/arc_style.py). Bind live marks to the source rows with
  `FigureBindings` and call `export_figure(fig, stem, rows, declared_panels,
  bindings=bindings, strict=True, strict_layout=True)` from
  [export_figure.py](scripts/export_figure.py). Deliver matching PDF, EPS, and
  UTF-8 TSV plus a PNG preview by default. Build `rows` from the plotted values,
  not pixels. To check a saved package, use `python scripts/export_figure.py
  --validate <stem> --panels a,b` with the displayed panel IDs; saved files alone
  cannot establish live mark-to-record coverage.
- Default to opaque colors and use `tint()` for opaque pastels. If transparency
  is scientifically essential, deliver a PDF with alpha plus an opaque EPS
  equivalent, or rasterize the affected whole axes together in EPS and disclose
  that clearly. Never rasterize only the translucent artist over a vector
  backdrop. The standard exporter rejects partial alpha but allows unpainted
  fills and strokes. For raster layers, flatten image alpha against the intended
  backdrop rather than assuming EPS will preserve the mask.
- Use `check_layout_collisions()` and inspect the **rendered PDF** at delivery
  size (§11 of the [rulebook](references/arc-style.md#11-render-verify-then-deliver)).
  Fix collisions, spine crossings, clipped labels, or incorrect arrow/leader
  direction; rerender. Check units, marks, typography, and embedded fonts.
  Use PyMuPDF or another verified PDF renderer for inspection. Ghostscript and
  PyMuPDF enable EPS–PDF visual comparison; report EPS visuals as **untested**
  unless the EPS was rendered and inspected.
- For a small relabel or tweak, preserve the design, scales, and untouched
  content. Re-export the affected package and inspect the changed area in context.
