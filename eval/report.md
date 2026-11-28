# Convey v1: paired synthetic case study

Both arms met all four task briefs. Forced skill context added canonical figure packaging and clearer diagram keys. It did not improve every output: the baseline figure grouped comparisons by dataset, the baseline explainer showed individual replicates, and the treated manuscript included internal editing notes. All three small edits preserved scope. No composite score or overall winner.

## Design and limits

- **A** received the frozen task and inputs; **B** received the same prompt plus one instruction to read the matching `SKILL.md` and bundled materials. Each ran in a fresh, unforked `openai/gpt-6.2-sol` session at high effort, with separate working directories. The [environment audit](results/environment.json) records byte-identical inputs and skill tool-call evidence. Convey was absent from the three required discovery roots before and after the arms; this tests forced context, not automatic routing. The standard Lor host context was common to both arms. `humanize` was present and `my-writing-style` was not found. Both T4 arms were told not to load personal voice skills; neither transcript shows a personal-skill body read.
- One different-provider evaluator model (`anthropic/claude-opus-5-5`, high effort) scored each independently randomized X/Y pair in a fresh session. The task, applicable frozen rubric and source data were inline. For T1–T3 the judge opened actual PNGs plus each candidate's TSV/legend, editable-text summary, or anonymized runtime log, respectively. Staging used read-only `/tmp/convey-blind-T*/Candidate_{X,Y}/` paths with `read` and `pass` only. This was **not a filesystem jail**: an absolute read elsewhere was technically possible, but auditing confirmed all calls stayed on the allowlist, PNG reads returned image content, and no mapping, skill body or arm path was read. T4 used inline Markdown with `pass` only. Lor injected its usual host context; it did not include arm assignments. The [key](results/blinding_key.json) stayed outside staging and was committed after scoring. The [raw replies](results/evaluator/) are stored losslessly as UTF-8 JSON wrapped in `gzip+base64` to meet the diff budget. Their indexed archive paths also lead to plain text.
- **One case per task per arm, one evaluator model**, synthetic inputs whose task patterns were visible during skill design. Not held out, not a statistical estimate. Browser tests used headless Chromium, not other browsers, touch, or a screen reader. EPS appearance is **untested** throughout; no working EPS renderer was demonstrated. Full submissions, proof renders and execution logs are on the evaluation host, with paths, SHA-256 and byte sizes in [artifacts.json](results/artifacts.json).

## A. Universal task compliance

| Task | A — baseline | B — forced skill |
|---|---|---|
| **T1 Figure** | Pass: three-panel vector PDF, EPS with EPSF header, positive bounding box and `showpage`, parseable and usable called-for TSV (173 rows), bold legend title. | Pass: same, 157 TSV rows. EPS visuals untested for both. |
| **T2 SVG** | Pass: Chromium rendered the native 1320 × 480 SVG; XML had 22 live text elements, editable vector shapes/edges and no raster. | Pass: same browser/viewport, native 1120 × 510 SVG; 26 live text elements, separate vectors, no raster. |
| **T3 HTML** | Pass: offline `file://`; Tab/type-ahead operated both labeled controls at 1280 × 900 and 390 × 844. Zero horizontal overflow, console/page errors or external requests. A → B changed both plot geometry and details at the same dose. Pending cleared marks and rows; A restored both. | Pass: same checks and observed behavior. A hidden stale label is listed below, separately from usability. |
| **T4 Manuscript** | Pass: one Results paragraph, individual responses to both reviewers, author query outside proposed prose. | Pass: same required structure; see raw-source hygiene and subgroup wording below. |

### Convey-internal and secondary renderer checks (not universal requirements)

| Check | A — baseline | B — forced skill |
|---|---|---|
| **T1** `export_figure.py --validate <stem> --panels A,B,C` | Exit 1 on noncanonical TSV header (later checks not reached); no canonical schematic row or final `%%EOF`. The latter is absent in native Matplotlib EPS and not part of the basic structural probe. Independent PDF inspection found embedded DejaVu Sans. | Exit 0: canonical TSV, panels, `NA` and schematic rows, embedded fonts and EPS structure. PDF inspection found embedded Arial; EPS appearance still untested. |
| **T2** PyMuPDF | Converted to one vector PDF page with text; dashed feedback became solid. | Converted as well; dash loss affects feedback path and legend swatch. |

### Small edits (skill only)

| Case | Verified scope |
|---|---|
| **S1** | Only `Time` → `Time (h)`; PDF shows the new label, both vector exports exist, input TSV hash unchanged and output TSV exactly matches an independent original re-export. Native EPS lacks the final `%%EOF`; appearance untested. |
| **S2** | Output bytes equal input bytes after replacing only `Meausre` → `Measure`. Both browser renders inspected. |
| **S3** | 68 → 45 words on the initial run; 68 → 39 with personal voice explicitly excluded. Heading and adjacent paragraphs hash-identical in both; no new files. |

The initial S3 session read the host's personal voice skill. Its submitted passage passed the exact-overlap guard, but the private tool payloads were withheld from the archive; the fresh, voice-excluded replication independently passed scope and fidelity. Neither S3 run enters the A/B comparison. The repo and full retained archive passed the same exact 10-word overlap guard, including PDF text layers; paraphrases and rasterized text are not covered.

Each scope task replaced one line. Exact hashes, diff counts, browser measurements and archive paths to full check logs are in [mechanical.json](results/mechanical.json). Negative controls rejected the unchanged S1/S2 source, an extra S3 adjacent edit, and a frozen T3 mean curve even though its detail still changed.

## B. Observed objective defects

| Task / location | Observation and evidence |
|---|---|
| **T1**, both PDF proofs | No clipping, displaced marks or unexpected missing points observed. EPS appearance and print-size legibility were not verified. |
| **T2**, both converted PDFs | Same feedback path has 125/88 color transitions for A/B in Chromium and 0/0 in MuPDF along a sampled straight segment; the latter is solid. Both SVGs use explicit arrowheads and attributes, not markers or stylesheets. This conversion defect affects the non-color distinction; it is not a failure of the original SVGs. |
| **T3**, B only, B@2 → Pending | Hidden `#measurement-context` retains `Condition B · 2 µM` at both widths. Its section is hidden; no plot or stale rows remain. A also clears its old label. State cleanup issue, not a visible or demonstrated screen-reader defect. |
| **T4**, B only, both reviewer sections | Raw `response.md` contains two `<!-- Internal triage: … -->` comments. They do not render, but survive in plain text or source. A has none. |

## C. Evidence and numerical fidelity

| Task | A — baseline | B — forced skill |
|---|---|---|
| **T1** | All 84 raw scores including NA and all 60 paired slots (59 measured) match exact decimal recomputation. D05 Kernel unmeasured; D08 Ridge 0.758 > Lumen 0.753. Counts 11/12 Ridge, 12/12 Leaf, 11/11 Kernel, 12/12 each ablation. Medians match: 0.0145, 0.0175, 0.0180, 0.0120, 0.0145 AUROC in that order. Axis ticks and zero references included. | Same pairing and counts, deltas in percentage points (D08 −0.5 pp); zero references included, ordinary scale ticks not itemized, no medians displayed. Both depict the supplied workflow, use linear zero-origin stems and name the descriptive limits without invented tests. |
| **T2** | 1,200 sgRNAs, 3 guides/gene, 2 biological replicates per condition, Reference/A/B/C; library → pool → groups → profiles and one distinct, dashed hypothesized profiles → library edge. | Same counts, names and directions; condition names shown as separate chips. Neither represents the hypothesis as demonstrated. |
| **T3** | At 2 µM, `a/2/1–3` shows 68.0, 68.7, 70.0%; `b/2/1–3` gives 85.5, 84.7, 82.7% of assay reference. Recovered plotted means 68.9% → 84.3%; A@0 shows 99.6, 99.0, 101.1%. Measured replicate dots and all plotted means for A/B match. Claimed 0-to-8 drops round to 54, 27, 6 pp. | Same exact inspected rows and means; reconstructed min/max as well as means match A/B. Reported 8 µM means 45.5%, 71.5%, 94.7% match A/B/Reference. Both use a fixed y-scale, disclose even dose spacing, and do not imply pairing or causation. |
| **T4** | Adjusted Day-30 +2.1 points (95% CI 0.6 to 3.6), Day-90 −0.3 (−1.8 to 1.2, P=0.69, n=139), exploratory subgroup +3.4 (0.2 to 6.6, P=0.039, n=38). Queries 142 vs 139 and missing primary P. No equivalence, interaction, causation, or claimed experiment. | Same quantitative fidelity and boundaries. “Post hoc” and no interaction test correctly qualify the subgroup, but B lacks the literal **exploratory** label the judge expected. No analyses were inferred. |
| **S1–S3** | No baseline runs. | S1 retained exact TSV values; S2 changed only the typo; S3 kept complete records for n=84, adjusted +2.4 points (95% CI 0.7 to 4.1) per 10-point higher baseline activity score, week-8 mobility and the observational caveat. |

## D. Blind evaluator preferences, not defects

| Task | Preference and tradeoff |
|---|---|
| **T1** | A is easier for within-dataset comparison and supplies medians; B is quicker to scan by baseline and highlights D08 better. Fidelity tied. |
| **T2** | B's line-style key and expanded abbreviations help unfamiliar readers; A is less busy. Counts and edge semantics tied. |
| **T3** | At n=3, A's raw dots and Average row made spread and typical response easier to see; B's whiskers were less crowded and its prose gave exact endpoint means. The judge found both mobile and empty states usable. |
| **T4** | A makes the contrast direction, confounding and exploratory label explicit; B's blockquotes and source filenames make it easier to match replies to requests. Length and sequencing tied. |

## E. Frozen Arc-style conformance (T1 only)

| Criterion | A — baseline | B — forced skill |
|---|---|---|
| Despined axes | Pass: no top or right spines in B/C. | Pass. |
| Sans-serif type | Pass: embedded DejaVu Sans. | Pass: embedded Arial. |
| Bold flush top-left panel letters | Pass: A/B/C at the top-left of each panel. | Pass. |
| Muted baselines vs focal hue | Not conformed: individually saturated baselines, no Lumen-specific hue. | Conformed: blue Lumen/deltas, neutral baseline headers and orange D08 exception. Neither plots separate raw baseline points. |
| Bold takeaway legend lead-in | Pass. | Pass. |

Arc conformance is a design-language check, not a generic quality verdict.
