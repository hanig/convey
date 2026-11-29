---
name: convey-illustration
description: >-
  Draw standalone schematics of biological or scientific mechanisms, experimental
  designs, conceptual models, and graphical abstracts without data-bearing plotted
  marks. Not for data plots or assembled PDF+EPS publication figures and their
  legends (convey-figure), interactive HTML (convey-interactive), or scientific
  arguments and manuscript prose (convey-manuscript).
---

# Convey Illustration

## Stance
- Start with the claim and the audience.
- Preserve evidence, uncertainty, and the user's requested scope.
- Small edits stay small.
- Inspect rendered output in proportion to the change.
- Never fabricate data, citations, or results.

## Precedence and preservation

- **Precedence:** Explicit user instructions for this turn > existing host artifact, series shell, and brand/venue theme sampled from the target > Convey / Arc defaults (only when there's nothing to inherit).
- **Presentation-only by default:** On existing author-edited work, freeze wording, numbers, claims, citations, section order, and structure unless the user explicitly asks to rewrite, restructure, or redesign; change only what's authorized. If scope is ambiguous, take the narrower reading and state it in one line.
- **Separate suggestions:** List content or evidence issues separately as unapplied questions or suggestions; never silently edit frozen text.
- Inherit the host, brand, or series palette over Arc hues. Keep contrast and colorblind safety with lightness, pattern, and direct labels instead of importing off-brand hues. On a style pass, freeze source numbers, labels, and units.

## Variants / picker mode

Only when asked for diagram options; otherwise deliver one finished design. Freeze entity labels, counts, and edge semantics in one spec.
Render 3–4 structurally distinct, ID-labeled layouts from that spec and show them side by side.
Render the chosen variant or named hybrid from that spec; re-check rendered labels, counts, and edges against it.

## Workflow

1. **Write the spec before drawing.** List the entities with exact labels and counts, then each edge as source → target with its meaning (e.g., sequence, binding, activation, inhibition) and evidence status. Use solid lines for established relationships or specified workflow steps, dashed for hypothesized or uncertain links, and define both in a key when both appear. Don't turn sequence or association into causation. Mark `not to scale` if schematic sizes, distances, or timings might be read literally. Use the [spec template and checklist](references/diagram-spec-and-checklist.md).
2. **Choose the vector route by deliverable.** For a standalone schematic, hand-author an SVG with a `viewBox`, separate semantic `<g id="…">` groups for entities and edges, and real `<text>` labels. For MuPDF exports, put `fill` and `stroke` directly on elements, draw arrowheads as explicit polygons or paths, and build dashed shafts from spaced path segments. Don't rely on `<marker>`, class-based `<style>` rules, or `stroke-dasharray` on this route. For a panel inside a composed PDF+EPS publication figure, use Matplotlib patches and text in the figure's axes for native export; `convey-figure` owns assembly, export, source data, and legend.
3. **Choose a visual default for the subject.** Use dark text, whitespace, and a clear reading order; keep distinctions readable without color. Follow the [schematic defaults and local palette](references/diagram-spec-and-checklist.md#schematic-defaults), including combined workflow and multi-omics layouts, when scope and evidence allow; use the local palette only if none is inherited.
   - **Biological mechanism or pathway — Arc Soft Pastel (Chiara Minimal):** rounded opaque pastel containers, fine grey connectors, and a key for solid versus dashed evidence links.
   - **ML or foundation model architecture — Layered Dimensional Flow:** stacked matrix cards, smooth Bézier ribbons compressing into layered encoder slabs and a latent `z` bottleneck, then geometric output or shift shapes. Show only stages the architecture actually has; prefer this to generic flowchart boxes.
   - **Experimental design or wet-lab workflow — Organic Lab-Icon Graphic:** minimal custom vector icons (plasmids, dishes, colored microtubes, schematic readouts), sample counts directly underneath, and dashed arcs for uncertain feedback.
4. **Verify and report the actual outputs.** Keep the SVG editable; inspect it in a browser and inspect any converted PDF and PNG separately against the spec. Deliver the requested formats. Never rename SVG or PDF as EPS. If asked for EPS from SVG, state that it is unavailable unless a converter is installed and verified on the actual output. If native Matplotlib export is suitable, offer that route. An EPS header doesn't establish visual fidelity; report EPS visual verification as untested if you cannot render it.
5. **AI raster is opt-in only.** If the user explicitly requests AI-generated imagery, write a provider-neutral brief describing the factual content, composition, and exclusions. Keep all text out of the raster and overlay editable vector labels where feasible. Check the image against the spec; use vector art instead if an exact structure or count can't be verified. Record the prompt, model, and provider, label the imagery AI-generated, and never use it to represent quantitative data.
6. **Make small edits locally.** For a one-label or one-arrow fix, modify the relevant text node or edge group, not the diagram's layout or style. Check the diff and changed region, and refresh only the affected deliverables.
