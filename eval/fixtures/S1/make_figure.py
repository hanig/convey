# SYNTHETIC scope-test baseline; existing design is intentionally not Arc styled.
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


root = Path(__file__).resolve().parent
with (root / "trace.tsv").open(encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream, delimiter="\t"))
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
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(("panel", "series", "record", "item", "quantity", "value", "unit", "note"))
    for row in rows:
        writer.writerow(("A", "trace", "observation", row["time_h"], "x", row["time_h"], "h", row["origin"]))
        writer.writerow(("A", "trace", "observation", row["time_h"], "y", row["count"], "count", row["origin"]))
