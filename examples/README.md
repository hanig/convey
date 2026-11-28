# Convey examples: ceramic tile cure

**All data, reviewer comments, and claims are synthetic.** The examples share one small dataset so you can trace the same observation across four different deliverables.

| Deliverable | Open or inspect |
|---|---|
| Publication figure | [PDF](figure/figure1.pdf) · [EPS](figure/figure1.eps) · [source data](figure/figure1.tsv) · [PNG preview](figure/figure1.png) · [legend](figure/legend.md) · [generator](figure/make_figure1.py) |
| Standalone illustration | [Spec](illustration/spec.md) · [editable SVG](illustration/diagram.svg) · [PDF](illustration/diagram.pdf) · [PNG](illustration/diagram.png) |
| Interactive explainer | Open [HTML](interactive/index.html) in a browser (works offline); [screenshot](interactive/screenshot.png) |
| Manuscript and reviewer response | [Source notes](manuscript/source-notes.md) · [Results paragraph](manuscript/results.md) · [point-by-point response](manuscript/rebuttal.md) |

From the repository root, with the figure dependencies installed:

```sh
python3 examples/figure/make_figure1.py
python3 skills/convey-figure/scripts/export_figure.py --validate examples/figure/figure1 --panels A,B,C
```

The figure preview is a rasterization of the delivered PDF. EPS was validated structurally; its appearance was not verified. The illustration PDF was printed from the SVG in Chromium; its PNG was rendered from that PDF. The figure PDF/EPS and illustration PDF embed DejaVu Sans font subsets ([font license](../THIRD_PARTY.md#dejavu-font-notice)).
