# Nature-grade figure design

## §0 Scope and precedence

Use §§2–5, 7–8 and 10–11 even for a single standalone plot. Start with `apply_nature_style()` in `scripts/arc_style.py`. Apply identity colors (§1), composition (§6), and narrative (§12) when the plot is part of a figure or paper; use the figure brief and manuscript pitch for that context. Preserve the user's scope, inherited style, and evidence as specified in the skill's precedence gate. The defaults below incorporate the amendments in §§9 and 13; §10 governs what belongs on the figure, and §12 governs the choice of hero.

## §1 Identity colors

| Role | Nature default |
|---|---|
| Focal model, method, or generated output (`ACCENT`) | `#3B6FA0`, saturated but not neon |
| Single neutral comparison (`GREY`, `GREY_LIGHT`) | `#B8B8B8`–`#D0D0D0` |
| Multiple comparisons (`GREY_DARK` to `GREY_LIGHT`) | `#767676` → `#D0D0D0` |
| Metadata (`META_GREY`) | `#888888` |
| Mutation, perturbation, error, or variant position (`RED_PERTURB`) | `#D62728` |
| Binary pass / fail (`PASS_GREEN` / `FAIL_MAGENTA`) | `#009E73` / `#C51B8A` |
| Reserved off-palette accent (`OFF_PALETTE_TEAL`) | `#2E8B8B` |

- **1.1 Focal vs. neutral.** Use exactly one saturated identity hue for the focal series across the figure and ideally across the paper. It may change between unrelated figure topics. Competing methods, baselines, controls, and natural references are neutral grey. When several share that role, use distinct, distinguishable steps on the grey ramp, darkest for the most relevant. Distinguish supervised/external from unsupervised comparators with `†` and/or diagonal hatching, never with a second hue.
- **1.2 Red is reserved.** Use red only to flag mutation, perturbation, error, or variant position, for example a tick, small ×, sequence arrow, or highlighted residue. Never use red as a data-series color.
- **1.3 Taxonomic hue families.** Give each top-level group a sequential hue family (e.g. greens for bacteria, blues for eukaryotes), with discrete steps for members. When two groups are contrasted on a continuous scale, use those same hues as the diverging poles.
- **1.4 Continuous maps.** Use `viridis` for generic continuous data, `cividis` for lookup tables or accessibility-critical plots, single-hue `Blues` for ordinal size or rank, and `RdBu_r` for signed values. Center a diverging scale at the semantic reference (e.g. 0, 1.0, or a reference median), never the midpoint of the observed limits; include that center in the colorbar ticks. If two categorical palettes coexist, put separate legends by the first panel using each (e.g. family colors beside the scatter and phylum colors beside the inset), not in a shared strip.
- **1.5 Thread color, don't reuse its meaning.** Once a color identifies an entity, reuse it for that entity's lines, fills, markers, labels, halos, heatmap rows, and structure renders. The reader should not need to decode it twice. A method accent must not also be a category color anywhere in the same figure or in Figure 1. Where categorical colors are in scope, render a lone non-category histogram, count, or reference line in neutral grey. If an accent is necessary, reserve an off-palette hue paper-wide (e.g. `OFF_PALETTE_TEAL`) and keep it out of every categorical palette. Method comparisons with no such palette in scope keep the regular accent, subject to the Figure 1 exclusion. A hue collision is a **BLOCKER**.
- **1.6 Accent band, only to recover identity.** If the focal mark is invisible (e.g. zero-width) or coincident with neutral marks (e.g. several values at zero), use an accent row band so the band carries identity. Use opaque `tint(ACCENT, 0.82)` for EPS; if actual 15–20% alpha is essential, disclose an alpha PDF and opaque EPS equivalent, or disclose whole-axes rasterization for EPS. Don't add the band to a readable panel.

## §2 Axes, frames, and ticks

- **2.1 Box and padding.** Show all four spines at 0.6 pt, outward ticks 3 pt long and 0.6 pt wide, and no gridlines. Reserve a despined or axis-free treatment for embeddings and structure renders; embeddings turn the axes off entirely. Begin with `ax.margins(0.04)` and adjust limits for annotation room and at least one marker radius of padding on every side. No marker may touch a spine.
- **2.2 Wasted range.** If data occupy less than 40% of an axis, indicate an axis break with `╱╱` or start at the data floor with a clearly marked nonzero tick. Do not truncate magnitude-encoding bars; switch forms if needed. A gap has no coordinate: never put a reference line, threshold mark, or annotation there. If a threshold would fall in a gap, move a break boundary to it and label the threshold on that segment's inner-edge tick.
- **2.3 Log ticks.** Show `10²`, `10³`, or `1k / 10k / 100k`, not bare exponents.
- **2.4 Shared axes.** Show shared y-ticks and labels only at the left edge and shared x-ticks and labels only at the bottom edge of abutting small multiples (§6.7). Keep ticks for independent scales where needed; don't repeat a shared scale on inner spines.
- **2.5 Goodness cue.** If the axis label does not make direction obvious, draw a small upright `↑ better` or `← more deleterious` in the leftmost panel's margin, flush with the label or in an exterior corner gutter, once per row. Keep it out of the data envelope and on the figure, not caption-only. Use unrotated text or a separate arrow patch. A direction glyph in rotated text rotates too (`↑` in a 90° y-label reads as `←`): misdirection is a **BLOCKER**, even when the layout bounds pass.

## §3 Typography and labels

| Role | Final size |
|---|---|
| Panel titles, axis labels, series identity | 7 pt |
| Legend/key, value annotations, grey sublabels | 6 pt |
| Tick labels | 5 pt |
| Panel letters (sole role exception) | ~9 pt bold |

- **3.1, 3.10 Type ladder.** Use sans-serif (Arial or Helvetica, or disclose the fallback) and the three sizes set by `apply_nature_style()`. Apply bold lowercase letters (`a b c`), unpunctuated, just outside top-left on a common alignment. If text does not fit its role's size, shorten it or redesign the layout; no ad hoc 5.6 or 7.5 pt. Missing-category indicators are visible data/identity marks, not tick labels (§4.1).
- **3.2 Two tiers.** When metadata must be visible for identification, use a normal black name (7 pt) over a grey `META_GREY` line (6 pt, about 85% of the name size). Move contextual metadata such as `n` to the caption (§10).
- **3.3 Title the takeaway.** Above the axes, state the comparison or takeaway in plain language at regular weight, never all caps or bold. A perturbation title names the variable (e.g. “Cell subsampling”), not its direction, unless x runs in that direction. Apply the standalone read-aloud test and row-header exception in §10.1 and verify against every category (§8.4).
- **3.4 Italics.** Italicize species, genes, and abbreviated species codes (e.g. *mm*–*hs*). Keep common names roman. Expand the codes once at first appearance in the relevant caption (§10), rather than using panel space for the expansion.
- **3.5 Numbers.** Put the headline value (e.g. a mean or AUROC) on or beside its mark. Use two significant figures unless different rows would round identically; show the digit that distinguishes them. Text on fill must reach at least 4.5:1 contrast; white text only on fills darker than sRGB (119, 119, 119). For baseline greys use black text outside the bar end. If annotating values in a grouped chart, annotate the actual winner in every group. If you also annotate the focal series where it loses, identify the winner in grey (use a grey leader or glyph with black value text outside a grey bar). If those annotations exceed the budget, show fewer groups per panel or don't annotate the group values. Report P-values in the caption unless needed to prevent a misleading title; then use a grey subtitle, never significance-star brackets.
- **3.6 Counts.** Use `k`, `M`, `B`, `T` for large values (e.g. `9.3T tokens`, `580 kb`), not comma-grouped full numerals in labels.
- **3.7–3.8 Name things.** Identify comparators by method, checkpoint, or experimental condition, never bare “reference”, “baseline”, “previous”, “old”, or “v1”. Use a plain-language metric name on the axis; internal keys such as `gt_mrr` or `z_mix` belong only in parentheses after the readable name or in the caption. Gloss unfamiliar identities (§10.2).
- **3.9 Name scatter extremes.** Direct-label at least the maximum, minimum, and any displayed flagged or excluded point in a scatter of named observations. Use thin leaders. After rendering, check each leader endpoint is within one marker radius of the row it names; if another mark is nearer, the label is factually wrong.

## §4 Plot archetypes

- **4.1 Mean bars + raw strip.** Overlay all observations as a jittered strip (roughly 8 pt² markers) on mean bars; omit error bars because the raw spread is visible. Use opaque `tint()` to give light, translucent-looking fills; if true translucency (about 0.5 alpha for the raw strip) is needed, follow the disclosed PDF/EPS paths in §1.6. An optional median is a short contrasting tick (white on dark bars). For zero or subpixel bars show an identity-colored filled dot at zero or a 1.5 pt stub. For a missing grouped-bar category, center a horizontal `n.d.` or `—` in its slot at ≥7 pt, no lighter than `META_GREY` or the lightest data color; a named hatched ghost bar can also denote missingness. An empty slot implies zero. Never draw filled bars on a log value axis: their length depends on an arbitrary floor. Use a strip and median tick instead.
- **4.2 Strip + median.** With at most 40 observations per category, jitter the observations and add one bold median tick across the strip (horizontal for categorical x). Consider boxes or violins only above 40 and when distribution shape matters.
- **4.3 Stacked distributions.** Compare distributions on the same support in vertically stacked panels that share x, never as overlapping translucent histograms.
- **4.4 Heatmap as table.** Below roughly 200 cells, print the numeric value in each cell with legible contrast. Binary outcomes use green/magenta plus readable value or state cues; print the threshold once in the colorbar label.
- **4.5 Scaling curves.** Draw the mean per x as a thick line with bold markers; layer small, pale raw points from individual runs above the line. Use the same distinct summary glyph in all series (e.g. open circle or bold horizontal tick). Draw summary glyphs at lower `zorder` than raw points and size them so they never hide a raw point. Put a per-bin summary inside the observed x range of its bin; if it coincides with a raw x, offset it by at most 1.5% (in log space for a log axis), staying in range. If five or fewer runs span the full range, use thin connected lines (about 0.8 pt, an opaque tint approximating 0.5 alpha) and direct right-end labels. Without a summary line, those runs are primary: full-weight lines, markers, one direct label per run. Direct-label series at their right ends instead of using a detached legend.
- **4.6 Genomic or coordinate tracks.** Stack horizontal rows on shared bp/kb coordinates. Draw genes as filled polygons with arrows indicating strand, introns and UTRs as thin lines, promoters as small boxes, and coverage as filled areas. When absolute coordinates do not matter, replace x ticks with a scale bar such as `⊢ 5 kb ⊣`.
- **4.7 Prediction vs. observation.** Stack prediction/design and observed tracks next to one another; use identical x and color so alignment is the comparison. Mark targets with opaque grey `axvspan` rectangles and identify them in the key.
- **4.8 Embeddings.** UMAP, t-SNE, and PCA embeddings have no axes, ticks, or spines. Name clusters in surrounding whitespace with thin leaders and no arrowheads; use a frameless single-column `● name` key when applicable.
- **4.10 One observation per category.** Use a lollipop: one filled dot with a thin neutral stem to the semantic zero, and any value annotation beside its dot, not in a fixed column. Use a form with no stem if the reference cannot be represented on the scale.

### Extended archetype recipes

Use the same box for Cartesian axes, palette roles, and opaque export throughout. Use only estimates, intervals, and thresholds backed by the analysis.

- **Volcano / screen discovery.** Quiet background cloud; use position, shape, and distinguishable non-red colors for down/up hits, with white halos if needed. Dash the effect and FDR cutoffs, use adjusted P or q for the FDR line on a significance axis, and state the actual cutoffs. Label top hits with short verified leaders. **ROC:** If a target is specified (e.g. specificity ≥90%, so FPR ≤0.10), shade and label the qualifying region using an opaque tint, and mark the actual operating point if defined. Never invent a threshold or draw a reference line through an observed value.
- **Single-cell UMAP + marker dot plot.** Use 1:1 isotropic embedding geometry, axis-free, and direct white-halo centroid labels or leaders to whitespace for crowded clusters. On the marker plot use circle area proportional to fraction (0% means no dot) and a 20/50/80% size key. For signed scores use symmetric limits and a constant-slope diverging scale around `z = 0`, with a zero hairline on the colorbar.
- **Kaplan–Meier + Cox forest.** Use right-continuous `steps-post` curves with disjoint opaque `tint()` 95% CI step bands. If bands overlap, use aligned small multiples rather than clipping intervals. Direct-label curves (two tiers only if needed), and align the “Number at risk” data table under the corresponding x ticks. For Cox use a log axis and the external null `HR = 1.0`; draw a dashed null line only when it does not coincide with a plotted estimate. Use an accent band only under §1.6. Tabulate `HR (95% CI)` in a right-aligned data column; report P-values under §3.5/§10.
- **Stratum/stage sensitivity map.** Use `Blues` for ordered rank, or `cividis` for a continuous lookup table. In a small matrix print every exact cell value at ≥4.5:1 contrast; put denominators in the caption or keyed source table, not on top of cell values.
- **Genomic locus / CLIP + RNA motif logo.** Align exon/intron/UTR, signal, control, and signed effect on shared genomic coordinates; match signal/control scales. Use method vs. grey for different entities, or the same color for matched prediction vs. observation. Use a dashed external zero reference on the effect track only when it does not coincide with a plotted point. Mark the binding window with an opaque grey span across tracks and key it once. Build the Shannon information-content logo from normalized vector glyphs on a 0–2 scale in bits.
- **Attention/contact + pseudotime.** Plot a symmetric contact matrix square on an opaque sequential scale; never mirror asymmetric attention. Separate domain boundaries and use a crisp outline with a direct callout for an off-diagonal loop (red only when it marks a perturbation/variant). Use a symmetric zero-centered diverging scale for signed trajectory values, an independently keyed categorical module strip at left, a monotonic 0–1 pseudotime bar above with a distinct sequential map, and italic gene symbols.

## §5 Schematics and glyphs

- **5.1 Task card.** For benchmarks or evaluations, show a small in-figure card with input → model → output glyphs before the result (above or to its left), except for Figure 1's data-first hero (§6.5). Show the output the y metric measures, not just an arrow to the plot. For a comparison across a covariate show both methods and the covariate. Give both lanes identical input glyphs and depict both outputs with the same structure; no empty comparator box. Draw it in Matplotlib for native PDF/EPS composition.
- **5.2 Sequence.** Represent bases with filled, small rounded rectangles about 1.2× taller than wide; write model likelihood inline as `p(▮▮▮▮▮)`.
- **5.3 Organism ticks.** Add small line-art organism icons below or beside their text labels.
- **5.4 Zoom beam.** Use a filled trapezoid linking source region to detail, not arrows or connector boxes. Use an opaque `tint()` for EPS (or disclosed export paths for real translucency); the required source box for the hero inset is specified separately in §6.5′.
- **5.5–5.6 Make the glyph the key.** Show miniatures of custom marks (gene arrows, organism icons, sequence ticks), not generic swatches. Use the same words and glyphs in task-card keys and data labels. Give each schematic glyph a meaningful 1–3 word label (§10.2).

## §6 Layout and density

- **6.1 Setup, then evidence.** In Figures 2+, put the explanatory schematic or setup in panel `a` so readers know what is measured before reading the data. Figure 1 follows §6.5 instead.
- **6.2 Use whitespace for keys.** Use direct labels or a frameless, left-aligned single column of swatch-first entries (`■ label`) in natural whitespace, never a boxed key on data. Identify each distinct glyph; if a glyph is used in two colors, show both or key the shape in neutral black. Across a row with shared identities, label each series once, in the rightmost margin or shared key. Keep legend and direct-label text at least 6 pt clear of every spine.
- **6.3 One message.** Give the figure one sentence to show. Each panel states, supports, or bounds it; move other material to Extended Data or the supplement.
- **6.4 Nested facets.** Use one spanning row-band header per group rather than repeating a title in every subplot (e.g. metrics × species).
- **6.5 Open with a data hero.** Figure 1 panel `a` shows the broadest defensible claim at full scope: the atlas, tree, sequence space, or every benchmark model when needed for scope, not benchmark plumbing. Lead with three scope numbers and plain nouns (e.g. “138 species · 5.67k cell types · one shared embedding”), not metric names. Hide axes and `UMAP1/UMAP2` for an embedding. Put the small adjacent task card in panel `b`. This opening should make a general scientist stop and look; §12 chooses which image earns it.
- **6.5′ Hero zoom.** For a hero scatter, add one inset of a single cluster, with points colored by phylum/clade and 4–6 named exemplars from maximally distant taxa, leader-labeled. Draw a dashed bounding box on the hero at the source region. The inset should provide evidence of biological structure, not just show that the map is large.
- **6.6 Fill the box.** Use at least 75% of each panel's allotted rectangle for data. Fix mismatched aspect by changing the grid rather than padding a subplot: give a tall hero a `rowspan` and stack short, complementary panels alongside. Use non-uniform row heights instead of dead bands. A single-row figure stays ≤2180 px at 300 dpi (≈183 mm); adding a schematic or label gutter must not shrink the existing data panels. Reflow before compromising the data area.
- **6.7 One row is one panel.** For two or more subplots sharing y and differing only by x variable, abut them (`wspace ≤ 0.06`). Show the y-axis and its ticks and labels only on the leftmost subplot; suppress inner left-spine ticks, not just their labels. Keep one row title (§10.1), and let each x label identify what varies.

## §7 Anti-patterns

- No error bars on bars with raw dots, `*`/`**`/`***` significance brackets, boxed Matplotlib legends (`frameon=True`), or opposing red/green categories.
- No overlaid translucent histograms, evenly spaced colorbar ticks that miss the semantic center, or `tab10` for the focal/baseline comparison.
- No 45° x-tick labels: keep two tiers horizontal or use horizontal bars. Drop axis titles that just restate tick labels (e.g. “Model” over model names). Never leave the direction of goodness to the caption.
- Reference lines denote values from outside the panel's own sweep; never draw one at a plotted point's value. Use an observed-point annotation instead when the reference coincides.
- Keep connectors traceable: jitter coincident observations on a continuous x-axis by at most 2% (in log space for log x). Keep annotations at least 3 pt from other marks; offset a crowded label with a leader instead of overprinting dots or lines (intentional value-on-fill labels follow §3.5).

When unsure, use fewer hues, more direct identification, and raw data rather than extra summaries. Clarify the task with a schematic before the results except for the opening hero.

## §8 Data fidelity

- **8.1 Excluded or flagged rows.** Omit them or show them with a keyed open/hatched glyph distinct from both included raw observations and summaries (e.g. × or □ if summaries are open circles). Do not include flagged or excluded rows in the plotted summary of included rows.
- **8.2 Non-comparable conditions.** Arms with different `N`, epoch budgets, forced initialization, or different protocols are not peers. Separate with a thin rule or facet break and put `‡` on the label. If reasons differ, use distinct symbols (`‡`, `§`, `¶`), one per reason. Explain each once in the caption, not under each plot.
- **8.3 Self-consistency.** Before saving, trace each outcome label back to its definition and check every plotted row against the key, threshold, and title. Fix a contradictory figure, not the data.
- **8.4 Claim-title audit.** Verify a claim-title against every category before rendering. Qualify it (“on 3 of 4 pairs”) or use a descriptive title if the categorical evidence is mixed.
- **8.5 Denominators and conditions.** For each summary line/bar state `n` and the independent unit (e.g. “mean of two species pairs”). State each fixed variable/value in a small multiple (e.g. “25k cells, symmetric”) and the span or cut points of every bin/band used in a summary. Keep these in the caption, with span labels on the plot only when needed to identify plotted bins (§10).
- **8.6 Context trees.** A phylogeny shown for context (scope strip or species ribbon) uses a fixed reference topology; draw or map branch lengths onto the known tree. Do not infer a tree from a distance matrix and present it as the animal tree. UPGMA or neighbor joining on divergences is appropriate only if the inferred topology is itself the result.
- **8.7 One number per claim.** Use one defined canonical value for each runtime, accuracy, or count across panels, caption, and abstract. If two panels report different values for the same operation, reconcile the definition and the numbers before release.

## §9 Integrated amendments

The first two review rounds are binding in §§1–8: the grey ramp and restricted band; padding, cue placement and gap handling; title, precision, contrast and identity checks; zero and missing marks, run and summary layering, no log bars and single-observation lollipops; task-card parity; physical width, swatch ordering and label clearance; reference lines and overprint; and distinct flags, comparability symbols and banding. Apply §10 when an older placement rule would put caption material on the panel.

## §10 Label economy and identity floor

**Ceiling.** The plot shows the pattern; the caption explains context. Budget the title, axes/ticks, identities (once per row unless a panel introduces a mark), and at most 2–3 result annotations; never more than six narrative strings per panel beyond axes/ticks. Required identity labels are not charged to this ceiling. Keep value-on-mark for the headline result a reader would quote, with the winner rule when annotating grouped results. Read the others from the axes. Subtitles are off unless the title would mislead without one. Remove optional labels and reread the plot; if the message survives, leave them out.

**Caption.** Put `n` and its unit, fixed conditions, banding cut points, species-code expansions, the meanings of `‡/§/¶`, exclusion rationale, and methodological caveats in the caption. This overrides §§3.2, 3.5, 8.5 and 9 where their earlier placement would add context-only labels. Metric names belong on axes. Design for a general scientist rather than the author.

### §10.1 Titles must stand alone

Use readable takeaways rather than fragments or raw metric jargon. Read the title aloud to someone who has not seen the plot. If “Fewer cells” prompts “fewer cells what?”, use a title that states what held up under cell subsampling; “Robust to gene dropout” works when the data support it. For a small-multiple row varying one thing, omit individual titles: use one bold 7 pt header at the left (e.g. “Robustness”) and let each x label name its variable.

### §10.2 Identify every distinct mark

The caption can explain **why**, never be required to learn **what**. A distinct series, mark, comparator or glyph is non-removable if otherwise unidentified. Key a newly introduced marker or hatch on its own panel, even if other series are keyed once elsewhere. Name comparators in at most three self-explanatory words (e.g. “SAMap” or “no joint training”); if that cannot be done, propose moving it out of the figure rather than silently dropping evidence. Label each schematic glyph in one to three words (e.g. “ranked matches” or “true homolog ✓”); a bare bar, arrow or box is not an explanation. Add a short grey plain-language gloss or family name to unfamiliar identities (§10.2′), not just their specialist names.

### Caption template

**Figure N | Takeaway.** (a) Explain the data or the task, as laid out. (b) Define plotted marks and encodings, axes and units, intervals and reference lines. Give `n`, the independent unit, fixed conditions, summary banding, the test and correction when applicable, and the meaning of abbreviations and footnote symbols. Repeat panel-specific definitions as needed; skip inapplicable material rather than inventing it.

## §11 Render, verify, then deliver

Render a proof and call `check_layout_collisions(fig)` from `scripts/export_figure.py` with the intended export bounds. Inspect rendered text boxes against one another, visible spines, and canvas bounds. Shorten, move, or stagger colliding labels and rerender. Check the delivered-size PDF proof: no text touching other text, a spine, or the canvas edge; verify leader endpoints, actual arrow direction, mark clearance, legend clearance, and legibility. The helper also flags rotated arrow glyphs, but bounding boxes cannot establish that an upright cue points the *right* way or a leader names the correct mark. Use `export_figure(..., bindings=bindings, strict=True, strict_layout=True)` to gate publication on mark-to-record coverage and the layout checks. Fix failures before shipping, not after packaging.

With the skill's `scripts/` on the import path, `arc_style.py` provides:

| Use | Helpers |
|---|---|
| Local defaults, framing, panel letters | `apply_nature_style()`, `closed_box()`, `panel_letter()` |
| Color and opacity | `ours_vs_grey_palette()`, `tint()` |
| Labeling | `two_tier_label()`, `goodness_arrow()`, `end_of_line_labels()` |
| Raw and summary marks | `bar_with_strip()`, `strip_with_median()` |
| Inherited layouts / compatibility | `arc_style_context()`, `add_panel_label()`, `despine()` (use axis-off for embeddings) |

Helpers implement the common case, not every editorial rule. Set `fontsize=7` on direct series-identity labels (including `end_of_line_labels()`), choose limits before placing endpoints, and reserve space for the end gutter. Explicitly handle missing groups, log axes, and label/marker placement. Build and export within the style context. `export_figure.py` also provides `FigureBindings` for recording the data behind plotted marks.

**11.1 Don't re-decorate a passing panel.** Between review rounds, gratuitous backgrounds, marks, or labels on an already-passing panel are a regression. Stop and undo the added complexity rather than treating it as an advisory note.

## §12 Narrative first: the editor's eye

A handling editor reads the opening figure and abstract to decide whether the paper's story warrants review. Figure 1 hooks with the strongest supportable one-sentence pitch shown as data at full scope; an architecture diagram, a benchmark leaderboard, or a process flow is not the hook. The sequence should progress from **Figure 1: vision/scope** (what now exists) to **Figure 2: mechanism** (how), **Figure 3+: evidence** (whether it works, improves on alternatives, and holds up), to **final main figure: application** (what readers can do now). Move a figure or panel that does not advance that pitch to the supplement or propose cutting it, even if it meets every craft rule.

Reviewers can propose a missing panel with the specific analysis and data it would use. Move the strongest image into the opening figure, wherever it originally sat. Propose these changes without making unauthorized edits. §12 decides *which* hero to show and whether a hero is called for; §6.5 tells you how to draw it.

## §13 Integrated narrative-review amendments

Apply separate adjacent categorical legends and a paper-reserved off-palette accent (§1.4–1.5), fixed reference topology and canonical claim values (§8.6–8.7), a grey plain-language gloss where the identity floor would otherwise fail (§10.2′), and the no-regression stop for passing panels (§11.1).
