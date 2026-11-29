"""Recompute the Mercury screening composite from the published CSVs."""
import csv
from pathlib import Path

root = Path(__file__).resolve().parent
rows = []
for path in sorted(root.glob("*.csv")):
    with path.open(newline="") as file:
        rows.extend(csv.DictReader(file))
measured = [row for row in rows if row["decode_tps"] and row["loop_rep_rate"]]
speeds = [float(row["decode_tps"]) for row in measured]
loops = [float(row["loop_rep_rate"]) for row in measured]


def score(row):
    speed = (float(row["decode_tps"]) - min(speeds)) / (max(speeds) - min(speeds))
    loop = (max(loops) - float(row["loop_rep_rate"])) / (max(loops) - min(loops))
    return (0.35 * (row["coding_hit"] == "True") + 0.25 * float(row["legal_field_acc"] or 0)
            + 0.25 * speed + 0.15 * loop)


print(f"{len(measured)} scored / {len(rows)} records")
for rank, row in enumerate(sorted(measured, key=score, reverse=True), 1):
    print(f"{rank:2}  {score(row):.4f}  {row['model']}")
