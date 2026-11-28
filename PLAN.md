# Convey v1 — Project Plan

## 1. What Is Being Built

**Convey** (`hanig/convey`, local `/Users/hani/convey`) is a standalone, portable collection of four focused agent skills for scientific communication:

1. **`convey-figure`** — Data-bearing static publication figures: comparison choice, honest encodings, multi-panel composition, Arc style (Chiara's work) as the default visual language, publication legends, and a strict **PDF + EPS + companion TSV** export/validation contract.
2. **`convey-illustration`** — Conceptual models, mechanisms, and experimental designs: spec-first editable vector diagrams (SVG with PyMuPDF/browser rendering, or Matplotlib when embedded as a panel inside a composed PDF+EPS figure), provider-independent by default, with an explicit opt-in AI-raster branch that keeps labels as vector text.
3. **`convey-interactive`** — Interactive HTML reports, explainers, and data tools: framework-neutral single-file defaults, surface modes (`Read` / `Operate` / `Persuade`), deliberate typography/layout, distilled anti-slop craft floor, and rendered viewport/interaction inspection.
4. **`convey-manuscript`** — Scientific arguments, drafting/revising sections, figure integration, and reviewer rebuttals: evidence-bound scientific fidelity, capability-based composition with `my-writing-style` and `humanize` when installed, and a clean generic scientific fallback with zero private writing samples in the repository.

Plus a lightweight stdlib installer (`install.py`), exact upstream attribution (`UPSTREAM.md`, `THIRD_PARTY.md`, `LICENSES/`), representative synthetic/public examples, an A/B + independent-evaluator validation suite (`eval/`), and live host discovery/invocation verification (`docs/verification.md`).

## 2. Deliberately Out of Scope (v1)

- Changes to `brood-lord`, `humanize`, `my-writing-style`, or any other repository.
- Importing upstream frameworks, CLI suites, hooks, or paid image-provider integrations (e.g., K-Dense's 6-CLI suite/OpenRouter loop, Impeccable's 25 slash commands/binary/hooks).
- Copying private writing samples, voice measurements, or preprint figure artwork into Convey.
- Packaging Convey as a PyPI/npm package or host-specific plugin bundle.
- Claiming visual verification of EPS files on hosts lacking an EPS renderer (`pstopdf`/`gs`/`inkscape` absent on `MBA-26.local`).

## 3. Review Mode & Execution Policy

- **Review mode:** **Research mode** — selected by owner (Hani Goodarzi) on 2026-11-28 (`lor user ask` request `0ef9f16d-e02b-5f83-a703-c6f4379bc5f0`, option `recommended`). One review round by default; orchestrator may overrule non-hard-block findings with one-line PR records; 3-round ceiling.
- **Coding backend:** `lor/openai/gpt-6.2-sol`, `thinking: high` (owner-selected 2026-11-28).
- **Retry exposure:** `max_attempts: 2`, `retry.mode: "restart"`, `retry_limits.wall_seconds: 1200` (<= 20 min per interruption; owner-selected 2026-11-28).
- **Budget:** Zero GPU spend, zero direct API spend (Lor router + enterprise CLI seats only; owner-selected 2026-11-28).
- **Environments:**
  - `orchestration`: `/Users/hani/.local/state/convey/orch-venv` (Python 3.12 via `uv`, stdlib-only; created 2026-11-28).
  - `convey`: `/Users/hani/convey/.venvs/convey` (Python 3.12 via `uv`, synced from bootstrap-seeded `requirements.convey.lock`: `matplotlib`, `numpy`, `pandas`, `pillow`, `pymupdf`, `pypdf`, `pytest`).
- **Reporting cadence:** At approval, each unit/wave close, and final handoff; immediate escalation on blockers, `NEEDS_HUMAN`, budget, or mandate conflicts (owner-selected 2026-11-28).
- **Linear tracker:** Team `Arc` (default per `brood-project`), drafted offline and filed after single owner approval.

## 4. Decision Ledger

Planning committee session `convey-design` (`terra`, `muse-wonder`, `sonnet-5.5`; author excluded: `google/gemini-4-neon`). Round 1 + cross-critique (`--with-peers`) completed 2026-11-28; synthesis routed the host-install scope boundary to the owner.

| # | Decision | Made by | Rationale & Provenance |
|---|---|---|---|
| D1 | Repository at `/Users/hani/convey`, private remote `hanig/convey` (`main`) | Owner (2026-11-28) | Approved via `lor user ask` (`hanig_private`); created and verified 2026-11-28. |
| D2 | Four skills named `convey-figure`, `convey-illustration`, `convey-interactive`, `convey-manuscript` | Committee (3/3 unanimous) | Parallel singular nouns avoid collision with `scientific-writing`, `humanize`, and `my-writing-style`, and map 1:1 to the four v1 capabilities. |
| D3 | No runtime shared file; verbatim 5-line Stance block in every `SKILL.md` checked by `tests/test_contracts.py` | Committee (3/3 unanimous) | Individual skills symlinked/copied to host roots must work standalone without broken `../shared` relative paths. |
| D4 | All skill assets/references/scripts live inside each `skills/convey-*/` directory | Committee (3/3 after critique) | Ensures single-skill symlink/copy portability. |
| D5 | Composed publication figures (schematic panel + data panels, e.g., Arc Fig 1) are assembled/exported by `convey-figure` with schematic panels drawn in Matplotlib | Committee (3/3 after critique) + Host probe | Host probe confirmed no SVG→EPS converter (`inkscape`/`gs`/`pstopdf` absent); Matplotlib natively exports both PDF and EPS. |
| D6 | Companion TSV schema: one long/tidy TSV per figure (`panel, series, record, item, quantity, value, unit, note`) written at construction time + structural/vocabulary validation (with `--panels` for standalone CLI completeness checks) | Committee (2/3 `muse-wonder` + `terra`) + Plan review fix | Covers scatter/line/bar/errorbars, heatmaps (`cell`), stats (`stat`), reference lines (`reference`), and conceptual panels (`schematic` with `no numerical values`). |
| D7 | EPS transparency: default opaque artwork + `tint()` opaque pastels; export helper rejects partial transparency (`0 < alpha < 1`, permitting `alpha == 0` unpainted fills/strokes); if partial transparency is essential, deliver PDF with alpha + an opaque EPS equivalent (never single-artist uncomposited rasterization over vectors) | Committee + Plan review (`astra:3`, `astra:new:1`) | Host probe confirmed Matplotlib logs PS transparency drop to stderr and `PyMuPDF` cannot open EPS. Unpainted `facecolor='none'` / `edgecolor='none'` has `alpha==0` and is valid opaque vector art. |
| D8 | Personal voice integration: capability-based delegation to `my-writing-style` / `humanize` when discoverable; clean neutral scientific fallback when absent; local-only in-memory 10-word shingle leakage scan covering text files AND PDF text layers | Committee (3/3) + Plan review (`astra:6`, `astra:new:2`) | Prevents voice drift and private-sample leakage without false-failing on commonplace 8-word scientific phrases, and covers PDF text streams. |
| D9 | Forced-context quality A/B runs BEFORE global skill install; live host discovery, `S4` routing, AND a positive live invocation probe run separately after install; blind different-provider evaluator (`anthropic/claude-opus-5-5` with `--tools pass` and inline/staged anonymous artifacts, zero filesystem access to repo or key) separates universal task checks, Convey-contract checks, defects, fidelity, subjective preferences, and Arc conformance | Committee (3/3) + Plan review (`astra:9`, `astra:12`, `mythos-5.2:new:1`) | Prevents Arm A contamination, prevents judge access to blinding key/skills, distinguishes routing intent from live body loading, and avoids penalizing Arm A for Convey-internal schemas. |
| D10 | 8-unit DAG (`U0` -> parallel `U1..U5` -> `U6` -> `U7`), lean under Research mode; `requirements.convey.lock` seeded at bootstrap before U0; verbose logs/raw heavy EPS artifacts archived under `~/.local/state/convey/eval-runs/` with SHA-256 manifest in Git to stay well under 100k review-input chars | Committee + Plan review (`astra:2`, `astra:11`, `mythos-5.2:3`) | Eliminates clean-checkout bootstrap cycle and guarantees every PR stays bounded under 100k review-input chars. |

### Advisory Plan Review Record (`review.py --kind plan`)

- **Run:** 2026-11-28, two seats × two turns: `astra` (`openai/gpt-6.2-astra` via Lor) and `mythos-5.2` (`claude-mythos-5-2` via Claude Enterprise CLI); authors excluded: `google/gemini-4-neon`, `codex/gpt-6.1-terra`, `meta/muse-wonder`, `claude/claude-sonnet-5-5`. Verdict: `PLAN_FAIL` (advisory per `plan.gate-advisory`).
- **Dispositions (all concrete findings adopted into `plan.json` & `PLAN.md`):**
  1. `astra:1` / `mythos-5.2:1` (U0 missing Arc palette table needed by U2) -> **Adopted**: U0 `docs/contracts.md` now publishes the canonical Arc hex palette table.
  2. `astra:2` / `mythos-5.2:6` (U0 lock-file bootstrap cycle) -> **Adopted**: `requirements.convey.lock` is seeded in the bootstrap commit on `main` (and `.venvs/convey` built from it) before U0 dispatches.
  3. `astra:3` (EPS `alpha < 1` rejects `facecolor='none'` / `edgecolor='none'`) -> **Adopted**: U1 checks strictly `0 < alpha < 1` (partial transparency only).
  4. `astra:new:1` (single-artist rasterization in EPS loses vector backdrop compositing) -> **Adopted**: removed uncomposited single-artist `allow_rasterized_alpha`; guidance directs PDF-with-alpha + opaque EPS equivalent (or whole-axes rasterized EPS disclosed clearly).
  5. `astra:4` (CLI `--validate <stem>` had no independent panel list) -> **Adopted**: added `--panels A,B` flag; omitting it explicitly reports `panel_completeness: 'unverified (no --panels supplied)'`.
  6. `astra:5` (PDF font check didn't verify embedded TrueType vs unembedded base-14) -> **Adopted**: U1 asserts every PDF font has embedded xref / subset prefix AND is not Type 3.
  7. `astra:6` & `astra:new:2` (8-word shingle false-positive on boilerplate; PDF text omitted) -> **Adopted**: raised threshold to 10-word shingles (or >=2 distinct 8-word matches per file) AND added PyMuPDF text-layer scanning for PDFs.
  8. `astra:7` (copy-mode uninstall checked skill name only, not `source_repo`) -> **Adopted**: U5 checks `source_repo == str(resolved_repo_root)` in `.convey-managed`, tested with two mock checkouts.
  9. `astra:8` / `mythos-5.2:4` (repeatable `--target` unspecified in U5) -> **Adopted**: `--target` explicitly repeatable and tested in U5.
  10. `astra:9` (evaluator on shared sandbox could read blinding key/skills) -> **Adopted**: U6 invokes the blind evaluator with zero filesystem/shell tools (`--tools pass`), passing only anonymous rendered artifacts/text inline (or via isolated prompt packet), keeping `blinding_key.json` completely unreachable.
  11. `astra:10` (T3 interactive check didn't exercise filter transitions) -> **Adopted**: U6 exercises condition filter change and empty-state transition via `agent-browser`.
  12. `astra:11` / `mythos-5.2:3` (committing full logs + ASCII EPS in U6 could exceed 100k review chars) -> **Adopted**: full transcripts and raw heavy run artifacts live in `~/.local/state/convey/eval-runs/` with SHA-256 index in `eval/results/artifacts.json`; concise text deliverables, screenshots, mechanical JSON, evaluator replies, and `eval/report.md` commit cleanly well under 100k chars.
  13. `astra:12` (S4 tests routing intent, not live skill-body loading) -> **Adopted**: U7 runs both S4 routing AND a positive live body-load invocation probe per tested host.
  14. `mythos-5.2:2`, `5`, `7`, `8`, `9`, `new:1`, `new:2` -> **Adopted**: U0 freezes observable Arc criteria in `eval/rubric.md` and probes MuPDF SVG `<marker>`/`<style>` (rendering T2 SVGs in `agent-browser` for fair A/B visual judging); U6 separates universal task checks from Convey-internal checks and states the non-held-out case-study caveat; U7 runs `/Users/hani/convey/install.py` (durable checkout), uses the venv interpreter explicitly, and reconciles `UPSTREAM.md` + `THIRD_PARTY.md` against the final implemented skills.

### Owner Approvals Recorded (2026-11-28T20:33:02Z, `e4d0bc72-723b-5893-844f-97d05cecb746`)

1. **Plan & Linear filing:** Approved (`approve_all`) — file project `Convey` + 8 issues in Linear team `Arc` and dispatch `U0`–`U7`.
2. **Orchestrator mandate:** Confirmed (`confirm_no_expiry`) — `docs/orchestrator-mandate.md` active with no expiry (until revoked or mandate bytes change), Research mode, zero GPU/API spend.
3. **U7 host skill installation:** Approved (`install_and_keep`) — run reversible `/Users/hani/convey/install.py --link --target agents --target claude` after A/B runs complete, verify discovery/routing/live invocation, and **keep Convey installed** after v1 handoff.

## 5. Unit DAG and Round Ledger

```text
u0-foundation-contracts
  ├── u1-skill-figure        ┐
  ├── u2-skill-illustration  │
  ├── u3-skill-interactive   ├──> u6-eval-ab-and-judging ──> u7-discovery-examples-handoff
  ├── u4-skill-manuscript    │
  └── u5-installer           ┘
```

| Unit | Kind | Depends on | Scope | Lineage Rounds (max 3) | Status |
|---|---|---|---|---|---|
| `u0-foundation-contracts` | `code` | — | Root docs/attribution, `docs/contracts.md`, `docs/probes.md`, `tests/test_contracts.py`, `eval/tasks/**`, `eval/fixtures/**`, `eval/rubric.md`, `eval/scripts/**` | 1/3 | DONE (PR #1, `d8a4e1b`) |
| `u1-skill-figure` / `u1-skill-figure-r2` | `code` | `u0` | `skills/convey-figure/**`, `tests/test_figure.py` | 2/3 | DONE via `u1-skill-figure-r2` (PR #6, `376d507`; `u1-skill-figure` SUPERSEDED) |
| `u2-skill-illustration` | `code` | `u0` | `skills/convey-illustration/**`, `tests/test_illustration.py` | 1/3 | DONE (PR #2, `01d82f1`) |
| `u3-skill-interactive` | `code` | `u0` | `skills/convey-interactive/**`, `tests/test_interactive.py` | 1/3 | DONE (PR #4, `8ef8383`) |
| `u4-skill-manuscript` | `code` | `u0` | `skills/convey-manuscript/**`, `tests/test_manuscript.py`, `tests/test_no_private_leak.py` | 1/3 | DONE (PR #3, `6862858`) |
| `u5-installer` | `code` | `u0` | `install.py`, `tests/test_install.py` | 1/3 | DONE (PR #5, `303cd88`) |
| `u6-eval-ab-and-judging` | `code` | `u1-r2`–`u5` | `eval/results/**`, `eval/report.md` (raw artifacts archived externally with SHA-256 manifest) | 1/3 | DONE (PR #7, `c2adaf0`) |
| `u7-discovery-examples-handoff` | `code` | `u6` | `README.md`, `UPSTREAM.md`, `THIRD_PARTY.md`, `docs/verification.md`, `examples/**` | 1/3 | DONE (PR #8, `7c2fe3e`) |
