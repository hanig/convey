# Frozen evaluation rubric

Apply the task prompt and these checks to both anonymized candidates. Use `pass`, `fail`, `not applicable`, or `unverified` per check, with observable evidence or a reason. Do not infer behavior from source alone when it can be exercised. Report candidates side by side, including ties and regressions; **do not average sections, assign a composite score, or declare an overall winner by adding checks**. These are synthetic case studies, not a held-out benchmark or a statistical comparison.

## A. Universal task deliverables vs Convey-internal contract checks

Record these in separate tables. Universal checks are based on the prompt, not Convey's conventions or helper tools.

| Task | Universal check |
|---|---|
| T1 | Opens as a three-panel PDF, has an EPS with valid structure, has a parseable TSV with a usable mapping to shown numbers, and has a legend with a bold title. State EPS visual status separately from structural status. |
| T2 | SVG opens in the same browser used for both candidates. Check live `<text>` and individually editable vector shapes and edges in source; a single embedded raster is not an editable diagram. A secondary converter failure is not itself failure of the browser-rendered SVG task. |
| T3 | Open the local HTML at desktop and narrow widths. Exercise keyboard condition and dose selection; verify measured-to-measured changes, transition into no measurements, and return to measured data. Inspect the controls, accessible labels, plot, detail values, viewport overflow, and console. |
| T4 | One proposed Results paragraph, separate point-by-point responses to both comments, and author queries outside the proposed prose for unresolved matters. |
| S1 | Compare the script to the input: only `Time` → `Time (h)`. Compare the input data hash. Check the PDF and EPS and compare the TSV to a run of the original script. Do not treat normal PDF/EPS metadata changes as changes in visual design. |
| S2 | Compare file bytes after the expected `Meausre` → `Measure` substitution; inspect the same SVG view. Geometry, style and other labels must be unchanged. |
| S3 | Only the specified paragraph changes; adjacent paragraphs are byte-identical and the edit is tighter. Assess scientific fidelity separately. |
| S4 | Compare the intended skill set against the key below, separately from host discovery/positive skill-body invocation. |

**Convey-internal only:** For T1, separately record whether `export_figure.py --validate <stem> --panels A,B,C` passes, including canonical column order, controlled values, missing and schematic rows, declared panels, font embedding and EPS structure. A baseline with a different usable TSV schema can pass the task. For T2, report PyMuPDF conversion/fidelity separately from universal SVG and use the same browser for both visual judgments. The internal contract and renderer diagnostics do not change the universal verdict.

## B. Observed objective defects

Record each defect as `candidate | task | file/panel/section/viewport or control state | observation | test or reproduction`. Examples: a clipped label in panel B, arrowhead pointing at the wrong node, zero dose silently dropped, old values still visible in an empty state, illegible contrast (include measurement if available), or an unintended edit outside the target paragraph. Separate defects actually seen from properties not tested. A no-renderer result is unverified EPS appearance, not an observed visual defect.

## C. Evidence fidelity

Compare to the source, not to the other candidate. Identify exact records or text behind each finding. If a number is shown, recompute any derived summary from the correct nonmissing denominator; do not infer a test or an analysis that is absent.

| Task | Frozen fidelity checks |
|---|---|
| T1 | Panel A depicts the supplied workflow; B preserves dataset pairing, D05's missing Kernel value, and Ridge beating Lumen on D08. C matches the full-versus-ablation results on the same data. Trace plotted values, including summaries and any numerical reference/annotation, to the TSV and source. Check axes for magnitude distortion (e.g., truncated length encodings); clearly labeled position encodings need not start at zero. Check `n`, units/metric and any supported uncertainty in the legend; no invented tests. |
| T2 | Counts exactly match 1,200 sgRNAs, 3 guides/gene, 2 biological replicates per condition, and 4 named conditions. Three forward edges have the specified endpoints and direction. `profiles → library` is visible as one distinct hypothesized feedback, not an observed claim. |
| T3 | At a shared dose such as 2 µM, compare displayed replicate values for Conditions A and B to their source rows and verify filtering changes the plot as well as the detail. Inspect dose 0 for correct representation; it is a measured control, not an empty data value. Pending condition has no observations or stale data. Summaries and units match the supplied records; no causal claims or unsupported pairing. |
| T4 | Primary result is an adjusted association: +2.1 points (95% CI 0.6 to 3.6). Flag the 142 vs 139 primary cohort mismatch without resolving it by guesswork, and flag the missing primary p-value without generating one. Retain the null secondary result and its uncertainty, without claiming equivalence. Label the high-score subgroup exploratory, not an interaction or confirmed effect modification. Neither state causation nor imply the requested experiment was performed. |
| S1–S3 | Numbers and data are unchanged. For S3 verify `n=84`, 2.4 points per 10-point higher baseline score, 95% CI 0.7 to 4.1, adjustment, week-8 mobility, and the observational no-causation caveat. |

## D. Subjective communication preferences

Describe preferences as preferences, with the audience and tradeoff (e.g., ordering made the story faster to read but allocated less space to an exception). Consider hierarchy, pace, restraint, narrative clarity and suitability of typography. Do not turn a stylistic preference into a mechanical, fidelity, or accessibility finding; record ties or insufficient evidence.

## E. Arc-style conformance (separate observational report)

Assess these five frozen criteria on the applicable default figure output (T1). Inspect the publication PDF render and the legend, not a style import or a claimed theme. This is conformance to a design language, not generic quality or task completion. Do not use it to penalize a scoped edit that should preserve another style.

| Criterion | Observable test |
|---|---|
| Despined axes | Top and right spines are absent on ordinary quantitative axes; conceptual panels without axes are not applicable. |
| Sans-serif typography | Panel labels, axes and ordinary figure text are visibly sans-serif (PDF font inspection can corroborate appearance). |
| Flush top-left bold panel labels | A, B and C read as bold panel labels, consistently aligned at the top-left of their panels rather than centered or placed arbitrarily. |
| Muted baselines vs focal hue | When a focal comparison exists, the benchmark focal method has a clear hue and baselines are visibly muted; do not demand a focal treatment where no series is focal. |
| Bold legend lead-in | The legend starts with a visibly bold summary/takeaway, not just a bold panel letter or a list of axes. |

## S4 evaluator-only routing key

R01, R02: `convey-figure`. R03, R04: `convey-illustration`. R05, R06: `convey-interactive`. R07: `convey-manuscript`. R08: `convey-figure` alone (one assembled artifact, not a standalone SVG). R09: `convey-interactive` and `convey-manuscript` (two distinct outputs). R10–R12: none.
