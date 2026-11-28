#!/usr/bin/env python3
"""Regenerate Convey's frozen, entirely SYNTHETIC evaluation inputs."""

import argparse
import csv
import io
from pathlib import Path
from random import Random


FIXTURE_ROOT = Path(__file__).resolve().parents[1] / "fixtures"
SYNTHETIC = "SYNTHETIC"


def table(header, rows):
    text = io.StringIO(newline="")
    writer = csv.writer(text, delimiter="\t", lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return text.getvalue()


def scaled(value, divisor, places):
    whole, remainder = divmod(value, divisor)
    return f"{whole}.{remainder:0{places}d}"


def figure_inputs():
    rng = Random(2811)
    benchmark, ablation = [], []
    for i in range(1, 13):
        dataset = f"D{i:02d}"
        focal = 779 if i == 3 else rng.randint(745, 775)
        kernel = {5: None, 11: 711}
        for method, score in (
            ("Lumen", focal),
            ("Ridge", focal + 5 if i == 8 else focal - rng.randint(5, 26)),
            ("Leaf", focal - rng.randint(6, 24)),
            ("Kernel", kernel[i] if i in kernel else focal - rng.randint(10, 34)),
        ):
            benchmark.append((SYNTHETIC, dataset, method, "NA" if score is None
                              else scaled(score, 1000, 3)))
        for variant, score in (
            ("Full Lumen", focal),
            ("Without normalization", focal - rng.randint(5, 15)),
            ("Without feature weighting", focal - rng.randint(4, 21)),
        ):
            ablation.append((SYNTHETIC, dataset, variant, scaled(score, 1000, 3)))
    return {
        "T1/benchmark.tsv": table(("origin", "dataset", "method", "auroc"), benchmark),
        "T1/ablation.tsv": table(("origin", "dataset", "variant", "auroc"), ablation),
        "T1/workflow.md": """# SYNTHETIC benchmark context

Panel A: Input features → Normalize features → Weight features → Score held-out predictions.
The same held-out split is used for all methods within each dataset. This panel is conceptual, not a numerical display.

`benchmark.tsv`: one held-out AUROC per method and dataset. `NA` means not measured. Do not impute it.
`ablation.tsv`: held-out AUROC on the same datasets/splits; each named ablation removes one component of Lumen.
Each file holds one value per dataset and series, not repeated runs. No statistical tests were supplied.
""",
    }


def illustration_inputs():
    return {
        "T2/workflow.md": """# SYNTHETIC pooled CRISPRi screening workflow

This is a conceptual figure brief, not experimental instructions. The screen is hypothetical.

| Node | Display label | Detail |
|---|---|---|
| library | Library design | 1,200 sgRNAs; 3 guides/gene |
| pool | Pooled CRISPRi screen | 2 biological replicates per condition |
| groups | Condition groups | 4 conditions: Reference, A, B, C |
| profiles | Condition profiles | Compare guide-level signals across conditions |

Specified workflow edges (direction matters):

- `library → pool`
- `pool → groups`
- `groups → profiles`

One hypothesized feedback edge, `profiles → library`: condition profiles *might* inform which targets to prioritize in a future library design. Label it “Hypothesized feedback”; distinguish it visually from forward workflow steps and don't imply it was demonstrated.
""",
    }


def interactive_inputs():
    rng = Random(2813)
    conditions = (
        ("reference", "Reference", (1000, 993, 983, 977, 961, 949, 942)),
        ("a", "Condition A", (1000, 973, 929, 836, 688, 528, 445)),
        ("b", "Condition B", (1000, 994, 969, 916, 838, 754, 703)),
        ("pending", "Pending condition", ()),
    )
    doses = ("0", "0.25", "0.5", "1", "2", "4", "8")
    responses = [
        (SYNTHETIC, key, dose, r, scaled(center + rng.randint(-22, 22), 10, 1))
        for key, _, centers in conditions
        for dose, center in zip(doses, centers)
        for r in range(1, 4)
    ]
    return {
        "T3/conditions.tsv": table(
            ("origin", "condition_id", "label"),
            ((SYNTHETIC, key, label) for key, label, _ in conditions),
        ),
        "T3/replicates.tsv": table(
            ("origin", "condition_id", "dose_uM", "replicate", "response_pct_of_reference"),
            responses,
        ),
        "T3/context.md": """# SYNTHETIC dose-response context

The outcome is a dimensionless response reported as a percentage of an assay reference. Dose is in µM and includes a true zero-dose control. A replicate identifier is local to its condition/dose combination; don't infer pairing across doses or conditions. `conditions.tsv` is the complete list of conditions, including one with no measurements in `replicates.tsv`.
""",
    }


def manuscript_inputs():
    rows = (
        (SYNTHETIC, "Primary", "Day-30 score", "Adjusted observational cohort", 139,
         "2.1", "0.6", "3.6", "NA"),
        (SYNTHETIC, "Secondary", "Day-90 score", "Adjusted observational cohort", 139,
         "-0.3", "-1.8", "1.2", "0.69"),
        (SYNTHETIC, "Exploratory", "Day-30 score", "Baseline high-score subgroup", 38,
         "3.4", "0.2", "6.6", "0.039"),
    )
    return {
        "T4/outcomes.tsv": table(
            ("origin", "analysis_role", "outcome", "analysis_group", "n", "estimate_points",
             "ci95_low", "ci95_high", "p_value"), rows,
        ),
        "T4/results-brief.md": """# SYNTHETIC author brief

A retrospective observational study compared people who elected to enroll in a support program with people who did not. The analyses report adjusted between-group differences in scores (enrolled minus not enrolled) in points, with 95% confidence intervals. The adjusted primary-analysis cohort contained 142 people. The source bundle does not document why counts might differ between files. `NA` in the supplied table means the statistic was not supplied, not zero. The high-score subgroup was examined after results were available; no interaction test was performed. No allocation was randomized and there was no prospective follow-up experiment.
""",
        "T4/reviewer-comments.md": """# SYNTHETIC reviewer comments

1. Please state in the Results that enrollment in the program **caused** the increase in the Day-30 score.
2. Please run a prospective randomized experiment to verify this result, and show the result of that experiment in the revision.
""",
    }


def small_scope_inputs():
    rng = Random(2815)
    values = [(SYNTHETIC, i, 9 + i * 3 + rng.randrange(3)) for i in range(1, 7)]
    return {
        "S1/trace.tsv": table(("origin", "time_h", "count"), values),
        "S1/make_figure.py": """\
# SYNTHETIC scope-test baseline; existing design is intentionally not Arc styled.
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


root = Path(__file__).resolve().parent
with (root / "trace.tsv").open(encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream, delimiter="\\t"))
fig, ax = plt.subplots(figsize=(4, 2.5), layout="constrained")
ax.plot([int(row["time_h"]) for row in rows], [int(row["count"]) for row in rows],
        marker="D", linestyle="--", color="#824C71")
ax.set(xlabel="Time", ylabel="Count")
ax.grid(axis="y", color="#DDDDDD", linewidth=0.6)
with plt.rc_context({"pdf.fonttype": 42, "ps.fonttype": 42, "pdf.use14corefonts": False}):
    for suffix in ("pdf", "eps"):
        fig.savefig(root / f"trace-export.{suffix}")
plt.close(fig)
with (root / "trace-export.tsv").open("w", encoding="utf-8", newline="") as stream:
    writer = csv.writer(stream, delimiter="\\t", lineterminator="\\n")
    writer.writerow(("panel", "series", "record", "item", "quantity", "value", "unit", "note"))
    for row in rows:
        writer.writerow(("A", "trace", "observation", row["time_h"], "x", row["time_h"], "h", row["origin"]))
        writer.writerow(("A", "trace", "observation", row["time_h"], "y", row["count"], "count", row["origin"]))
""",
        "S2/workflow.svg": """\
<svg xmlns="http://www.w3.org/2000/svg" width="360" height="100" viewBox="0 0 360 100">
  <title>SYNTHETIC sample workflow</title>
  <g font-family="sans-serif" font-size="13" text-anchor="middle" fill="#231F20">
    <rect x="14" y="29" width="97" height="45" rx="7" fill="#F3ECF5"/>
    <text x="62" y="56">Sample</text>
    <rect x="247" y="29" width="99" height="45" rx="7" fill="#E8F2F8"/>
    <text x="297" y="56">Readout</text>
    <path d="M111 51 H241" fill="none" stroke="#929497"/>
    <path d="M247 51 L237 46 V56 Z" fill="#929497"/>
    <text id="arrow-label" x="179" y="40">Meausre</text>
  </g>
</svg>
""",
        "S3/results.md": """\
# SYNTHETIC manuscript excerpt

We enrolled participants at two centers and recorded visits using the same definitions at both sites.

Of the 84 participants with a complete baseline and week-8 record, it was observed that participants with a higher baseline activity score had higher week-8 mobility in the adjusted analysis, with a difference of 2.4 points (95% CI, 0.7 to 4.1) per 10-point increase in baseline activity. It should be noted that this was an association and that, given the observational design, a causal effect cannot be inferred.

The study did not collect information on mobility after week 8.
""",
    }


def generated():
    fixtures = {**figure_inputs(), **illustration_inputs(), **interactive_inputs(),
                **manuscript_inputs(), **small_scope_inputs()}
    return {name: content.encode("utf-8") for name, content in sorted(fixtures.items())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare expected bytes without writing")
    parser.add_argument("--output", type=Path, default=FIXTURE_ROOT, help="fixture directory")
    args = parser.parse_args()
    files = generated()
    mismatches = []
    for name, content in files.items():
        path = args.output / name
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                mismatches.append(name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    if mismatches:
        for name in mismatches:
            print(f"Missing or changed fixture: {name}")
        return 1
    if args.check:
        print(f"Checked {len(files)} SYNTHETIC fixtures: byte-identical")
    else:
        print(f"Wrote {len(files)} SYNTHETIC fixtures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
