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
| Pastel schematic container — sky | `#E8F2F8` |
| Pastel schematic container — sage | `#EDF5EF` |
| Pastel schematic container — lilac | `#F3ECF5` |
| Pastel schematic container — peach | `#FCEFE9` |
| Pastel schematic container — neutral grey | `#EFF0F0` |
| Primary ink | `#231F20` |
| Connector grey | `#929497` |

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

## Legend template

**Figure N | Takeaway.** (A) Describe the schematic or define the plotted marks
and encodings. (B) State the comparison, axes and units, and what points,
intervals, and reference lines denote. Give `n` and its unit of replication,
name the test and correction if applicable, define the uncertainty interval,
and expand abbreviations. Repeat panel-specific definitions as needed; omit
inapplicable entries rather than inventing them.
