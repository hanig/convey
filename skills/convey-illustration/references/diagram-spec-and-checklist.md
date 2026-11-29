# Diagram spec and checklist

## Spec (fill in before drawing)

```text
Claim and audience:
Deliverable / formats / final width:
Entities: ID | exact display label | count (or unknown / not applicable)
Edges: source ID → target ID | meaning / label | established, specified,
       or hypothesized / uncertain | supporting evidence or source brief
Reading order and grouping:
Key: line patterns, arrowheads, symbols, abbreviations
Scale: what is literal? Add “not to scale” where needed.
```

Use a solid shaft for established or specified links and a dashed shaft for hypothesized or uncertain links. If both are present, key them explicitly (e.g., “Specified steps” and “Hypothesized feedback”). A pointed tip indicates direction, not by itself causality; define its meaning in context. Use a bar tip only for inhibition and define it in the key; use an unheaded line or an explicit label for undirected association. Connect the actual source and target, not just the nearest boxes. Never encode evidence status by color alone.

## Schematic defaults

Use these defaults when scope, evidence, and accessibility allow; use inherited colors when available. Keep text legible, groups well spaced, and reading order clear.

- **Biological mechanism or pathway — Arc Soft Pastel (Chiara Minimal).** Set entities in rounded, opaque sky, sage, lilac, peach, or grey containers from the palette below. Use fine grey connectors and whitespace instead of heavy borders. Key solid established links versus dashed uncertain or hypothesized links, with arrowheads defined by meaning.
- **ML or foundation model architecture — Layered Dimensional Flow.** Stack input matrices or cards; use smooth Bézier compression ribbons into layered encoder slabs and a labeled latent bottleneck (`z` when applicable). Lead out to geometric schematic output manifolds or shifts. Use this instead of generic flowchart boxes where it shows the actual transformations; don't imply a measured distribution, dimensionality, or shift with decorative geometry.
- **Experimental design or wet-lab workflow — Organic Lab-Icon Graphic.** Draw clean, minimal custom vectors for plasmid rings, petri dishes, colored microtubes, or mini UMAP/readout panels as appropriate. Use schematic icons, not data-bearing marks. Put exact sample counts and their units directly under the relevant stages. Route feedback arcs away from the main flow; dash uncertain feedback, not established steps.

### Combined layouts

- **Multi-stage wet-lab + mechanism workflow.** On an airy white canvas, run
  numbered lab icons across the top row and feed down into one horizontal
  mechanism band. Use whitespace rather than heavy nested boxes to group steps.
- **Multi-omics causal graphical abstract.** Use three columns, left to right:
  stacked multi-omics input cards; an Arc soft-pastel causal regulatory network;
  translational readout cards. Use solid causal arrows for established links
  and flat T-bar tips perpendicular to inhibition edges. If the spec includes
  hypothesized feedback, route its spaced-dash arc apart from the main flow.
  At the bottom, key the edge types explicitly and add `Schematic; not to scale`.

## Arc schematic palette

| Role | Hex |
|---|---|
| Pastel schematic container — sky | `#E8F2F8` |
| Pastel schematic container — sage | `#EDF5EF` |
| Pastel schematic container — lilac | `#F3ECF5` |
| Pastel schematic container — peach | `#FCEFE9` |
| Pastel schematic container — neutral grey | `#EFF0F0` |
| Primary ink | `#231F20` |
| Connector grey | `#929497` |

## Output routes

| Route | Output | Capability and check |
|---|---|---|
| Hand-authored SVG in a browser | Editable SVG | Retain named groups and live text; inspect in a browser. |
| SVG through PyMuPDF | PDF and PNG | Tested marker heads disappeared, class-based fills turned black, and `stroke-dasharray` rendered solid. Use per-element `fill`/`stroke`, explicit arrowheads, and spaced `M … L …` path segments for dashes. Inspect the exported PDF and PNG independently of the browser view. |
| SVG through a separate verified converter | EPS, if supported | Not provided by the SVG/PyMuPDF route. Confirm the converter can produce EPS, check the EPS structure, and inspect a rendered view for fidelity when possible. Without a verified converter, report EPS unavailable from SVG. |
| Matplotlib patches and text in the composed figure | Native PDF and EPS | Use opaque pastel fills, not partial alpha: PostScript renders partially transparent paint opaque. Unpainted (`none`) fills and strokes are fine. Inspect PDF and check EPS structure; without a working EPS renderer, report EPS visual verification as untested. |

## Inspect the diagram against the spec

- Read every label for exact spelling, case, units, and abbreviations. Verify entity counts and every annotated number against the spec.
- Trace every edge from source to target. Check direction, arrowhead placement, and the distinction between specified or established and hypothesized or uncertain links. Confirm the key and any `not to scale` note.
- Check the render in grayscale and at final print size: text, tips, and dashes remain legible; nothing collides, clips, or relies on color alone.
- Confirm there is no baked-in `Figure N:` title; keep figure numbering and publication legends outside the artwork.
- Inspect the editable SVG and each delivered derivative for missing arrowheads, incorrect fills, and font or layout shifts. For a small edit, check that unrelated elements are unchanged.
