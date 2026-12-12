---
name: convey-manuscript
description: >-
  Builds scientific arguments, drafts and revises manuscript sections, integrates
  figures, legends, and evidence into prose, and prepares reviewer rebuttals and
  cover letters. Not for making or editing publication figures, source data, or
  legends (use convey-figure), standalone scientific diagrams (use
  convey-illustration), or interactive reports (use convey-interactive).
---

## Stance
- Start with the claim and the audience.
- Preserve evidence, uncertainty, and the user's requested scope.
- Small edits stay small.
- Inspect rendered output in proportion to the change.
- Never fabricate data, citations, or results.

## Precedence and preservation

- **Precedence:** Explicit user instructions for this turn > existing host manuscript, series, or venue style sampled from the target > neutral standalone defaults (only when there is nothing to inherit).
- Freeze existing author-edited prose (wording, numbers, claims, citations, order, and structure) unless asked to draft, revise, tighten, or restructure. Change only what's authorized; if scope is ambiguous, state and take the narrower reading.
- Keep evidence and claim audits report-only unless revision is requested; list other content or evidence issues separately as unapplied suggestions.
- On cosmetic or formatting passes, freeze visible text. Diff it before and after: flag non-whitespace changes and revert unauthorized edits, report `visible text unchanged` when verified, or say if the check couldn't run.

## Build the argument

- **Claim before number:** Lead with the supported claim and describe the pattern in words. Give one representative headline comparison with its uncertainty, then point to the table for full values if available. Use one main claim per Results paragraph; give the estimate, not just a significance label. Preserve negative, null, adverse, and inconclusive findings when they bear on the question.
- Match verbs to the strength of evidence using the [verb ladder](references/fidelity-and-rebuttals.md#verb-ladder-and-claim-consistency). Keep verbs and hedges aligned across sections, flag conflicting claims or numbers without choosing one, and don't weaken supported claims to appease hypothetical reviewers. State the finding or documented resource rather than just what was studied.
- For a full section or draft, give each section a job: the Introduction identifies the gap and question; Methods specifies the design and analyses actually used; Results answers the question with observations and estimates; Discussion interprets those findings, tests alternative explanations against the evidence, and bounds the conclusion. Use the **skim test**: the abstract, headings, section openings, and figure captions should carry the full argument together. In a cover letter, explain the contribution and why it fits the venue; verify any novelty claim or required declaration.
- When drafting or revising content, reconcile Methods and Results: check the endpoint, population, comparison, time point, exclusions, denominators, and analysis actually run. Label results confirmatory, exploratory (including post hoc), or descriptive according to their provenance. Do not convert an association into a causal claim or a non-significant result into equivalence.
- Do not invent numbers, citations, experiments, or administrative boilerplate. If information is missing or sources conflict, ask a specific author question or mark the gap `[TODO: ...]`; do not silently resolve it or present the draft as submission-ready.

## Integrate figures without restyling them

- Check every figure-derived number, `n`, and panel callout in the prose against the figure's source data TSV and legend. Match the specific panel, comparison, unit, time point, analysis population, and uncertainty. Check what `n` counts (for example, independent samples rather than technical replicates).
- Put the finding in the prose and point to the panel that supports it; leave encoding details to the legend. If the display, TSV, and legend disagree, flag the discrepancy; resolve it against the underlying result before finalizing any authorized content revision. Route changes to the figure package to `convey-figure` rather than restyling it here.

## Revise and respond

- For a small edit, revise only the requested span. Keep the surrounding structure, claims, numbers, citations, and qualifiers intact; flag any necessary change outside the span rather than silently expanding the edit.
- **Cutting to a length limit:** State the spine in 1–3 sentences, then use the [cutting checklist](references/fidelity-and-rebuttals.md#cutting-to-a-length-limit) to triage paragraphs, protect key evidence and qualifiers, and recalibrate claims after authorized cuts.
- **No revision narration in manuscript prose:** Keep “In this revised version” and “As requested by the reviewer” in the rebuttal letter, not the manuscript body.
- **Edit verification:** Compare numbers, citation keys, labels, and URLs before and after authorized edits; log reasons for changes. For full-manuscript edits, offer the [opt-in fresh-reader check](references/fidelity-and-rebuttals.md#edit-verification).
- Use [verify_manuscript.py](scripts/verify_manuscript.py) for delivered-source hygiene, cosmetic visible-text diffs, and advisory before/after inventory diffs.
- For each rebuttal item, quote the reviewer's comment verbatim, then classify the request as scientific, statistical, editorial, or unsupported. Identify which claim, analysis, or display it affects. Reconcile the data and displays before editing the prose; then recheck any affected abstract, results, and cross-references.
- State what actually changed and where (section, figure/panel, or final line numbers). If nothing changed, give a factual correction or explain directly why the request cannot be supported and what limit remains. Do not claim an analysis or experiment was done if it was not. Keep reviewer material within the authorized review context.
- Keep internal triage notes separate: never leave HTML comments (`<!-- ... -->`) in delivered prose or reviewer responses.
- Inspect the changed output in context for broken callouts, citations, or misplaced text; check the rendered revision when available and appropriate to the edit.

See [Fidelity and rebuttals](references/fidelity-and-rebuttals.md) for the verb ladder, cutting and verification checklists, and response template.

## Voice composition

For text delivered in the user's voice, check the host's discovered skill list. Load `my-writing-style` and/or `humanize` if available there, and defer voice and register decisions to the available personal skills. `convey-manuscript` owns argument, evidence, and structure; the personal skills own voice and must not change the evidence or scope.

If neither personal skill is available, use clean, neutral scientific prose: direct active voice where appropriate, hedging calibrated to the strength of evidence, consistent terminology, and no filler. This is a standalone fallback, not an imitation of anyone's voice. Do not copy personal style rules or claim to reproduce a personal voice.
