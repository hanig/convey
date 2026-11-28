Status: live (confirmed by Hani Goodarzi 2026-11-28T20:33:02Z, no expiry, input_request_id e4d0bc72-723b-5893-844f-97d05cecb746)
Date: 2026-11-28
Title: Orchestrator mandate (Convey)
Purpose: This file is the orchestrator's authority for the Convey project (hanig/convey). It is owner-originated: it becomes effective when the repository owner confirms/merges it, and that confirmation is the grant.

# Orchestrator mandate — Convey

The orchestrator drives the loop between the other roles: dispatch, gate, adjudicate, merge, record, advance, drain, re-dispatch. The coordinator judges units and holds authority. The review gate refutes claims. The workers do the work. This file says what the orchestrator may decide alone.

## Granted, without asking

- Dispatch and re-dispatch units within the approved Convey plan (`plan.json`, up to `max_attempts: 2` per unit within declared `retry_limits`).
- Run the review gate (`review.py` / `committee.py`) from the orchestrator's Lor session, and reproduce any finding before acting on it.
- Open pull requests from an anchored attempt ref in `hanig/convey`.
- Merge pull requests in `hanig/convey` that satisfy the Research-mode adjudication policy below.
- Overrule reproduced non-hard-block reviewer findings under *Research mode* below, with one-line reasons recorded in the PR body and no committee/concurrence step.
- Record merge receipts, advance the DAG, and drain Convey Linear tracker intents in team `Arc`.
- Spend on approved Lor-routed and enterprise CLI review, committee, coding, and independent-evaluator seats (zero direct OpenAI/OpenRouter/Anthropic API spend, zero GPU spend).
- Run the reversible Convey skill installer (`install.py`) into owner-approved local discovery roots during U7 host verification (after A/B runs complete), following the owner's chosen post-handoff retention setting.

## Bounded by

- The Research-mode hard-block list below: no overrule reaches a secret/credential exposure, private writing-sample leakage into tracked files, silent data/result corruption, weakened tests/guards, failure on the main path of intended use, or fabricated/misbound evidence.
- No force-push and no history rewriting, ever.
- No weakening of a test, guard, or assertion to make something pass. Fix the subject or report the failure.
- No action outside `hanig/convey`, its Linear project in team `Arc`, its local state directory `~/.local/state/convey`, and the explicitly owner-approved local discovery roots during U7 verification.
- Zero changes to `brood-lord`, `my-writing-style`, `humanize`, or any other repository.
- Zero private writing samples or excerpts from `humanize` / `my-writing-style` committed to `hanig/convey`.
- Cost discipline: prefer Lor-routed and enterprise-subscription CLI seats; do not incur direct API or GPU spend.

## Always stop and ask

This list is complete. Nothing outside it is a reason to stop a confirmed run.

- Any decision that requires reinterpreting or changing the owner's goal or the four Convey v1 capabilities.
- Anything exceeding approved scope, budget, retry limits, or permissions.
- Any outward action whose approval is missing (including making `hanig/convey` public, touching another repository, or installing into unapproved host paths).
- Evidence that stays inconclusive after bounded investigation.
- Any change to this mandate file.
- New, renewed, extended, or differently scoped authorization.

## Review mode: Research mode (owner-selected 2026-11-28)

- **One review round by default.** A unit gates once on the orchestrator's Lor session (`--escalate` / `standard` profile with `--author openai/gpt-6.2-sol`). A second or third round runs only when a hard-block finding was repaired and needs verification (ceiling: 3 rounds per logical unit).
- **Hard-block list:** (1) secret/credential or private writing-sample exposure; (2) loss or silent corruption of data, results, or preserved work; (3) weakened test, guard, or assertion; (4) failure on the main path of intended use; (5) unauthorized/destructive action or fabricated/misbound evidence.
- **Honesty in the record:** `REVIEW_FAIL` and `REVIEW_CLAIMS_REFUTED` are never relabeled as `REVIEW_PASS`; overruled non-hard-block findings are listed one line each in the PR body with reason.
