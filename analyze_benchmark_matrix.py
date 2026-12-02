#!/usr/bin/env python3
import argparse
import json
from qcore.matrix_analysis import analyze_matrix

p = argparse.ArgumentParser(description="Evidence-gated analysis of a completed Q-CORE matrix")
p.add_argument("matrix_dir")
p.add_argument("--output", default=None)
a = p.parse_args()
try:
    report = analyze_matrix(a.matrix_dir, a.output)
except Exception as exc:
    print(json.dumps({"analysis_status":"BLOCKED_OR_FAILED",
                      "error_type":type(exc).__name__,"error":str(exc)}, indent=2))
    raise SystemExit(2)
print(json.dumps({"analysis_status":report["analysis_status"],
                  "matrix_cells":report["matrix_cells"]}, indent=2))
