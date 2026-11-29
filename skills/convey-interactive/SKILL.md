---
name: convey-interactive
description: >-
  Builds interactive HTML reports, scientific explainers, exploratory data interfaces, and custom web artifacts with deliberate typography, layout, and interaction. Not for static publication PDF/EPS figures (use convey-figure), standalone vector diagrams (use convey-illustration), or manuscript prose and reviewer responses (use convey-manuscript).
---

# Convey Interactive

## Stance
- Start with the claim and the audience.
- Preserve evidence, uncertainty, and the user's requested scope.
- Small edits stay small.
- Inspect rendered output in proportion to the change.
- Never fabricate data, citations, or results.

## Choose the surface

- **Read** — Reports and explainers: lead with the question or supported claim and put the evidence nearby. Keep prose in a calm 60–75ch column where space permits; put visual identity in the frame, not in competition with the prose.
- **Operate** — Explorers and dashboards: use familiar standard controls with predictable labels and placement. Favor scanability and data clarity over styling that makes the tool harder to use.
- **Persuade / Experience** — Showcases: give the page a distinctive composition and one strong visual or interactive idea. Keep the claim legible and the interaction discoverable without spectacle.

## Plan and build

1. **Set scope.** Refinement preserves; redesign replaces. For a small edit, keep the existing layout, type, palette, and interaction patterns outside the requested change. Do not turn cleanup into a redesign. A requested redesign can replace the design system, not the evidence.
2. **Plan in two passes.** First name 4–6 color tokens by role (such as canvas, ink, muted ink, rule, focus, and one accent), choose 1–2 intentional typefaces, and sketch the layout and primary interaction. Use the [craft floor](references/craft-floor.md) for Read/Operate layout cues and critique the plan against its anti-slop catalog before coding. Remove elements that don't help the audience read, compare, or act. For a refinement, work from the existing design and critique only the proposed change.
3. **Use the simplest compatible stack.** Default to a self-contained, single-file HTML/CSS/JS artifact that opens locally: no build step, external CDN, or framework dependency. In an existing project, use its conventions; honor a framework the user requests without introducing one otherwise.
4. **Keep evidence usable.** Label sources, units, uncertainty, and filter context. Offer visible exact values or a static/data download; never make hover the only way to obtain evidence. Implement reachable states for no matches and, where applicable, loading and failure.

## Inspect what the reader will use

- Render at about **1280px** desktop and **390px** narrow. Inspect hierarchy, reading width, overflow, and whether controls and their results stay legible. For refinements, inspect the affected surface and check that adjacent layout and behavior remain intact.
- Exercise actual controls, not just screenshots. Change filters, check that the displayed data follow the selection, enter and recover from the empty state, and trigger loading and error states where applicable. Navigate by keyboard through the main interaction and check visible focus and logical order.
- Use whatever the host provides: `lor artifact preview` for rendered inspection, `agent-browser`, a local/headless browser, or equivalent. A still preview doesn't exercise controls. If either render or interaction checks aren't possible, do structural checks and report precisely what remains unverified.
