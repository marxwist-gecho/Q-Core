#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from qcore.benchmark_matrix import build_matrix, run_matrix

p = argparse.ArgumentParser(description="Predeclared Q-CORE surface-code benchmark sweep")
p.add_argument("--output", default="benchmark_matrix")
p.add_argument("--distances", default="3,5,7")
p.add_argument("--error-rates", default="0.001,0.003,0.005")
p.add_argument("--calibration-shots", type=int, default=2000)
p.add_argument("--holdout-shots", type=int, default=10000)
p.add_argument("--base-seed", type=int, default=20261203)
p.add_argument("--run", action="store_true", help="execute all matrix cells; without this flag only writes the plan")
a = p.parse_args()
distances = [int(x) for x in a.distances.split(",") if x]
rates = [float(x) for x in a.error_rates.split(",") if x]
plan = build_matrix(distances, rates, a.calibration_shots, a.holdout_shots, a.base_seed)
out = Path(a.output)
out.mkdir(parents=True, exist_ok=True)
(out / "matrix_plan.json").write_text(json.dumps(plan, indent=2, sort_keys=True) + "\\n")
if not a.run:
    print(json.dumps({"status":"PLAN_CREATED_NOT_EXECUTED", "cells":len(plan["cells"]),
                      "plan":str(out/"matrix_plan.json")}, indent=2))
    raise SystemExit(0)
summary = run_matrix(plan, out)
print(json.dumps(summary, indent=2))
raise SystemExit(0 if summary["matrix_status"] == "PASS" else 2)
