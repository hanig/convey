# Honest encodings and accessibility

- Start bars and areas at zero when extent encodes magnitude. For a narrower
  scientifically relevant range, use points or lines with visible limits or
  a clearly labeled inset instead of clipped bars. Compare like units, sample
  sets, and denominators.
- Name the statistic, uncertainty (e.g. SD, SE, 95% CI), `n`, and the independent
  unit. Expose relevant variation and avoid a summary that hides contrary data.
- Mark missing and censored values explicitly and distinguish those states from
  observed zero. On log scales, state how zero and nonpositive values are
  handled; don't silently exclude them or insert an arbitrary pseudocount.
- Map values to **area**, not radius, for size-encoded circles. Use ordered,
  perceptually meaningful color scales; mark the reference for diverging scales.
- Prefer aligned panels with a shared comparison axis to dual axes. Use matching
  limits for comparisons unless different scales are necessary and clearly labeled.
- Use a colorblind-safe palette with redundant shape, line style, or text.
  Inspect at final size in grayscale and check contrast against the background
  and neighboring marks; don't rely on hue alone to carry the claim.
