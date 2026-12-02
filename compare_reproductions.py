#!/usr/bin/env python3
import argparse, json
from qcore.independent_compare import compare_run_directories

p = argparse.ArgumentParser(description="Compare two independently executed Q-CORE run directories")
p.add_argument("run_a")
p.add_argument("run_b")
p.add_argument("--output", default="reproduction_comparison.json")
args = p.parse_args()
report = compare_run_directories(args.run_a, args.run_b)
with open(args.output, "w") as f:
    json.dump(report, f, indent=2, sort_keys=True)
    f.write("\\n")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["comparison_status"] == "PASS" else 1)
