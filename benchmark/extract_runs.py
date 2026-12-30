"""Flatten the public raw runs into data/runs.csv. Usage: python extract_runs.py <folder with the cloned scbench and spatialbench repos>"""
import csv, json, sys
from pathlib import Path
root = Path(sys.argv[1]); rows = []
for bench in ("scbench", "spatialbench"):
    for f in sorted((root / bench / "trajectories").rglob("result.json")):
        task, *setup, run, _ = f.relative_to(root / bench / "trajectories").parts
        grade = (json.loads(f.read_text()).get("result") or {}).get("grader_result") or {}
        rows.append([bench, task, "/".join(setup), run, int(bool(grade.get("passed")))])  # no grade counts as a fail
with open("data/runs.csv", "w", newline="") as o:
    w = csv.writer(o); w.writerow(["benchmark", "task", "setup", "run", "passed"]); w.writerows(rows)
print(len(rows), "runs")
