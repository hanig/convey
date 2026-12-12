# Fidelity and rebuttals

## No-fabrication checklist

- Trace each factual claim to the supplied data, protocol, or verified literature. Open cited sources and check that they support the exact claim; do not guess identifiers, quotations, or citation details.
- Check estimates against denominators, units, analysis populations, tests, and intervals. Compare the reported methods with what was actually done; never fill gaps with plausible methods or experiments.
- Verify any statement about ethics, consent, registration, funding, conflicts, authorship, or availability. Ask the author or mark an item missing or unverified instead of filling in boilerplate.

## Match the claim to the evidence

| Distinction | What to write |
|---|---|
| Observation vs. estimate | Report what was recorded, then identify which quantities were calculated or inferred. Give the target, units, and uncertainty of an estimate. |
| Interpretation vs. speculation | Explain what the finding supports given the design and its limitations. Mark untested explanations or mechanisms as hypotheses, not findings. |
| Association vs. causation | Use associational language unless the design and its assumptions justify a causal inference. An adjusted association alone is not a causal result. |
| Non-significance vs. equivalence | Report the estimate and interval, including meaningful effects the interval does not rule out. Equivalence requires a justified margin and a suitable analysis; a non-significant difference is not evidence of equivalence. |
| Confirmatory vs. exploratory vs. descriptive | Name the prespecified outcome and analysis for a confirmatory result and disclose deviations. Label post hoc choices as exploratory. Keep descriptive summaries separate from confirmatory inference. |
| Binary outcome | Report events and denominators by group for the same population and time point. When called for, give absolute and relative effects with uncertainty. Distinguish risk differences (percentage points), risk ratios, and odds ratios; do not infer absolute risk from a relative effect without baseline risk. |

## Preparatory triage (internal — do not paste into the response)

Classify each request as scientific, statistical, editorial, or unsupported. Identify the affected claim or result and resolve evidence conflicts before writing. For scientific or statistical requests, check the design, analysis, and displays; for editorial requests, clarify without changing the claim; for unsupported requests, identify the premise or evidence gap.

## Point-by-point rebuttal

```markdown
> **Reviewer [number], comment [number]:** [Verbatim comment]

- **Response:** Answer the concern directly. If the request is supported and the work is complete, state the result and the specific change. Otherwise correct the premise, explain the limitation, or specify what is still pending without suggesting it has been done.
- **Location:** Give the actual section, figure/panel, or verified line numbers for the change. If unchanged, say so and give the reason.
```

## Verb ladder and claim consistency

| Reporting verbs | Required support |
|---|---|
| `prove` | A theorem with a valid proof under the stated assumptions. |
| `show` / `demonstrate` / `establish` | Direct evidence that rules out relevant alternatives within the claim's scope. |
| `find` / `observe` / `report` | A direct empirical result within the tested conditions. |
| `suggest` / `indicate` / `hypothesize` | An inference or proposed explanation, not a direct result. |

- **Claim consistency:** For the same claim, keep the verb rung and hedge level aligned across the abstract, introduction, Results, captions, and conclusion. Flag both locations of conflicting claims or numbers; do not silently choose a value or version of the claim.
- **Avoid underclaiming:** Do not weaken supported claims because a reviewer might object. Replace empty “we study/explore/investigate” contributions with a finding or a concrete, documented artifact such as a dataset, protocol, or tool. If neither is supported, flag the gap.
- **Claim before number:** State the pattern in words, then give one representative headline comparison with its baseline and any uncertainty needed to interpret it. Outside the abstract, refer readers to an existing table for full values rather than repeating them in the prose.
- **Skim test:** On a full section or draft, check whether the abstract, headings, section openings, and figure captions together convey the problem, gap, idea, evidence, and implication. Flag missing links rather than editing beyond the authorized scope.

## Cutting to a length limit

**Spine test:** State the core claims in one to three sentences. Classify each paragraph as Central (states a core claim), Supporting (needed to understand or assess one), Ancillary (relevant but not necessary), or Off-spine (unrelated to the core claims).

Within the authorized scope, cut or relocate in this order:

1. **Repeated points:** Keep the most useful statement and any restatement needed to understand a section or summary on its own.
2. **Remaining signposts and roadmaps:** Keep links readers need to follow the evidence.
3. **Unrelated background and citation lists:** Keep prior work and comparisons that establish the gap.
4. **Minor, secondary, or exploratory results:** Move them to the Supplement. Keep failures and counterevidence that change a central claim in the main text.
5. **Full parameter lists and sweeps:** Move them to the Supplement. Keep enough of the procedure and conditions in the main text to reproduce the work in outline.

**Protect:** Nonredundant hedges, qualifiers, limitations, and counterevidence; reasons for method choices and details needed for reproduction; topic sentences and necessary framing; standalone caption credits and permissions; fair credit, acknowledgments, and disclosures.

**After cutting:** Recalibrate the scope and wording of each affected claim to the remaining evidence, including evidence relocated to the Supplement. Do not weaken a claim merely because its evidence moved. Update affected cross-references.

## Edit verification

- **Mechanical invariant check:** On authorized content or tightening edits, use a diff or inventories to compare numbers, citation keys, LaTeX and section labels, and URLs before and after. Check occurrences in context, including relocated material. Nothing should be silently added, changed, or dropped; log authorized changes and removals with their reasons in the edit report.
- **No revision narration in manuscript prose:** Keep “As requested by the reviewer” and “In this revised version” in the rebuttal letter or change log only. State the scientific content directly in the manuscript body.
- **Opt-in fresh-reader check:** For full-manuscript edits, run this only if the user opts in. Give a clean reader or subagent only the edited manuscript paths, without the prior draft or edit notes. Ask for the main claim in one sentence and verbatim quotes of passages they cannot follow, undefined terms, and unsupported claims. Discard findings whose quotes do not occur verbatim; never ask whether claims need extra defensive caveats.

Adapted from K-Dense's `scientific-writing` guidance on scientific fidelity and peer review and `alstonlo/camera-ready` manuscript-editing guidance (MIT).
