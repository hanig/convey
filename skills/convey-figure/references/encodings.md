# Honest encodings and accessibility

Use these checks with the Nature-grade rulebook (`references/arc-style.md`, relative to the skill root). A style default is never permission to change the evidence.

- **Compare like with like.** Use matching units, denominators, sample definitions,
  and limits. Align panels on a shared comparison axis instead of using dual axes.
  Separate non-comparable arms and key their symbols in the caption; define the
  differences rather than suggesting a head-to-head result.
- **Respect what a mark measures.** Start extent-encoding bars and areas at zero;
  for a narrower relevant range use points, lines, or a clearly marked inset.
  For a break in an axis, label the retained range and don't put marks or text in
  the gap. Use strips with medians instead of filled bars on log value axes.
  Explain how zero and negative values are handled on log scales; don't silently
  drop them or add an arbitrary pseudocount. Scale size-encoded circles by area,
  not radius.
- **Distinguish zero, missing, censoring, and exclusion.** Give a true zero a
  visible mark, missing a named slot or key, and censored values their own
  encoding. Keep flagged/excluded rows out of summaries and distinguish any
  shown from both included observations and summary glyphs.
- **Show variation honestly.** Expose raw observations; don't add error bars to
  bars that already show the raw strip. Name the statistic, the type of any
  uncertainty interval (SD, SE or 95% CI), `n`, and the independent unit in the
  caption. Give fixed conditions and bin boundaries there too. Show relevant
  contrary data; don't let a pooled rank hide exceptions. An external reference
  must not be drawn at a point in the panel's own sweep.
- **Redundantly encode identity.** For focal comparisons use one accent and
  stepped neutrals, with shapes, hatches, line styles, or named identities so hue
  alone is never required. Reserve red for mutation, perturbation, error, or
  variant position; use green/magenta for binary pass/fail. Use perceptually
  ordered maps and label the semantic center of a diverging scale. Key different
  categorical palettes separately wherever each first applies.
- **Inspect the actual proof.** At delivery size check grayscale, text contrast
  against its fill (at least 4.5:1), and distinguishability from neighboring marks.
  Verify all titles, keys, thresholds and leader endpoints against the source
  rows; make sure the upright direction cue points the right way. Use the §11
  layout check as well as visual inspection. Make identity readable on the
  figure; leave methodological context to the caption.
