# Arc style for publication figures

Use white backgrounds, restrained color, clear typographic hierarchy, and direct
labels. The palette is role-based, not a series order or a reason to favor a
method. Use focal blue with muted baselines only for a focal comparison; in
other cases choose distinguishable categorical colors of comparable emphasis.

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

On white, `#99D8C9` (1.61:1) and `#41AE76` (2.78:1) fail 3:1; pair light stops with dark end-of-curve text and use darker curve ink (`#2B8CBE` or `#084081`) if needed.

- Use Arial or Helvetica sans-serif, or a disclosed fallback. At final size,
  start around 8–9 pt for labels, 7–8 pt for ticks, and 10–11 pt bold for panel
  letters. Align letters flush top-left and use a shared gutter across panels.
- Remove top and right spines on ordinary Cartesian plots. Use outward ticks
  and 0.5–0.75 pt spines; keep reference or grid lines lighter than the marks.
- Prefer direct callouts with short leader lines when they don't obscure data.
  Use a delta annotation only for an explicit, meaningful comparison; state its
  direction, scale, and units. Use a compact key when direct labels would clash.
- Depart from these defaults for journal requirements, established semantic
  colors, or plot geometry (for example, a heatmap or a boxed image). Preserve
  legibility and evidentiary balance rather than forcing a palette or despining.

## Plot archetypes

Use these defaults for new plots when evidence, accessibility, and scope allow; use inherited colors when available. Use intervals and thresholds from the actual analysis; don't invent them to fit the design.

- **Benchmark or method comparison — Cleveland lollipop / dot-and-whisker.** Draw light horizontal stems from a meaningful baseline reference, with mean dots and 95% CI whiskers. Use focal blue (`#00589D`) only for a justified focal method, with baselines in slate (`#475569`). Right-align direct numeric labels in a common gutter. Use this instead of heavy bars; show or disclose dataset-level exceptions rather than letting a pooled rank hide them.
- **Group distributions and replicates — open strip with offset mean ± 95% CI.** Plot individual observations as hollow or opaque pastel-filled rings with colored outlines. Put a distinct mean dot and thick 95% CI bar beside the strip so neither masks the observations. Identify the unit of replication and prefer boxes or violins only when distribution shape is the primary claim.
- **Ordered scaling, capacity, or dose-response — sequential teal-to-navy.** Assign `ARC_SEQUENTIAL_TEAL_NAVY` light-to-dark in order of the levels and label each curve at its end rather than using a detached legend. Keep strokes and labels readable on white; add contrasting outlines, line patterns, or markers if color alone is not enough.
- **Differential or screen discovery — Arc volcano.** Draw the muted background cloud in `#CBD5E1` and significant down/up hits in `#00589D`/`#D55E00` with white halos. Dash the effect and FDR thresholds and state their values; on a significance axis use adjusted p-values or q-values for the FDR line. Label top hits with short, non-overlapping leader lines and use sign and position as well as color.
- **ROC or threshold figures.** For a target threshold specified by the user or data (e.g., specificity ≥ 90%, so FPR ≤ 0.10), shade and label the qualifying region and mark the actual operating point if defined; never invent a threshold.

## Extended archetype recipes

- **Single-cell UMAP + marker dot plot.** Use isotropic 1:1 scaling, direct
  white-halo centroid labels (no legend box), and miniature bottom-left axis
  arrows. In the dot plot, scale circle area (not radius) strictly linearly from
  `0%` (no dot), with a `20/50/80%` size key. Use symmetric limits and a
  constant-slope diverging colormap centered at `z = 0`; mark zero with a
  hairline on the colorbar.
- **Kaplan–Meier survival + multivariable Cox forest.** Draw right-continuous
  `steps-post` curves with disjoint, opaque `tint()` 95% CI step bands. If CIs
  overlap, use aligned small multiples rather than clipping the intervals. Use
  direct two-line curve callouts and put the `Number at risk` table immediately
  below the plot, with counts aligned to the x-axis ticks. For Cox, use a log
  scale, a soft sky (`#E8F2F8`) focal-row band, a dashed vertical `HR = 1.0`
  line, and right-aligned `HR (95% CI)` and `P` columns.
- **Stratum/stage sensitivity heatmap.** Use the sequential teal-to-navy ramp
  (`ARC_SEQUENTIAL_TEAL_NAVY`); put the exact value and `n` in every cell. Choose
  dark or white text by fill luminance to achieve at least `4.5:1` contrast.
- **Genomic locus / CLIP browser + RNA motif logo.** Stack an exon/intron/UTR
  gene model, a focal signal (`#00589D`) and control on matched scales, and a
  delta/effect track with a dashed `0` baseline. Align them on one genomic
  coordinate x-axis and span all tracks with an opaque pale vertical highlight
  at the binding window. Draw the Shannon information-content logo with
  normalized vector glyphs on a `0–2.0` scale in bits; no raster dependency.
- **Attention/contact matrix + pseudotime trajectory heatmap.** Draw the
  symmetric matrix as an exact square on an opaque white-to-teal-to-navy
  sequential scale; never mirror asymmetric attention scores to fit. Add
  domain-boundary dividers and a crisp vermilion (`#D55E00`) outline and
  direct callout for the off-diagonal loop. Use a symmetric diverging scale
  centered at `0` for the pseudotime heatmap, with a categorical module strip
  at left, a monotonic `0 → 1` pseudotime bar above in a distinct colormap, and
  italic gene symbols.

## Legend template

**Figure N | Takeaway.** (A) Describe the schematic or define the plotted marks
and encodings. (B) State the comparison, axes and units, and what points,
intervals, and reference lines denote. Give `n` and its unit of replication,
name the test and correction if applicable, define the uncertainty interval,
and expand abbreviations. Repeat panel-specific definitions as needed; omit
inapplicable entries rather than inventing them.
