# Craft floor for interactive scientific artifacts

## Surface modes

| Mode | Optimize for | Practical choices |
|---|---|---|
| Read | Understanding the claim and evidence | Use a 60–75ch prose measure on wide screens. Give figures room when the data need it. Put character in the frame, not in distracting body typography. |
| Operate | Finding, filtering, and comparing data | Use native controls where they fit; keep labels, units, and applied filters visible. Align comparable numbers and place results next to their controls. |
| Persuade / Experience | Making a supported idea memorable | Build around one composition or meaningful interaction. Use motion only when it explains a change; make the evidence available without it. |

### Scientific layout cues

Use these as starting points, not templates; respect the user's design direction
and existing conventions. Stack regions in reading order on narrow screens.

- **Read — editorial explainer.** Use a high-contrast serif display headline
  on a quiet neutral canvas and dark, high-contrast active pill tabs. Leave
  generous whitespace around the focal SVG chart and its linked exact-values
  table to the right; keep both in sync when the tab changes.
- **Operate — benchmark dashboard.** Use a crisp dark identity strip at the
  top and a clean left filter rail beside the live-updating SVG chart and
  sortable exact-values leaderboard. Update both from the same filter state.
  Bold the best value in each column according to metric direction (higher or
  lower is better), not the current sort order.
- For new 2–3-row headline summaries, compact cards can replace a dense table when scanning matters more than column lookup; keep tables for exact column-by-column comparisons.

## Anti-slop catalog

Don't reach for these as defaults. Replace them with structure that follows the material.

- SaaS card grids and nested cards: group by meaning with alignment, whitespace, or a simple rule.
- Warm-cream/terracotta and neon-on-black palettes: choose colors for this audience, material, and contrast needs, not the latest template.
- ALL-CAPS eyebrows and gratuitous `01/02/03` numbering: use descriptive headings; number only a meaningful order.
- Left-accent border strips on rounded boxes and gradient text: use readable type, placement, and weight for emphasis.
- Scattered fade-up entrances: show content when ready; reserve a transition for a change that matters.
- Emoji standing in for icons: use a clear text label or a conventional, accessibly named icon.

## Accessibility and states

- Meet WCAG contrast: at least **4.5:1 for text** and **3:1 for essential UI boundaries, focus indicators, and graphical marks** against adjacent colors. Don't encode a distinction by color alone.
- Use `font-variant-numeric: tabular-nums` for columns or readings that readers compare. Include units and align comparable values.
- Use semantic HTML and real, labeled controls. Keep `:focus-visible` unmistakable and unobscured; keep focus order logical. Honor `prefers-reduced-motion` by removing nonessential animation.
- Give real empty/loading/error states distinct messages: “No measurements match these filters. Clear filters.”, “Loading measurements…”, “Couldn't load measurements. Try again.” Use active-voice microcopy. Announce dynamic result status when it isn't otherwise obvious to assistive technology. Don't simulate loading for inline data or report a load error as zero results.

## Scientific integrity

- Preserve data provenance: name the source and version or date, distinguish synthetic from observed data, and explain transformations, exclusions, units, sample sizes, and uncertainty where relevant. Never show missing observations as zero or as measured values.
- Keep exact values available without hover: show them in text or a table, or provide a static/data download with labels and units. Preserve enough context to distinguish the filtered display from the full dataset, including in downloads.
