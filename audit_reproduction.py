#!/usr/bin/env python3
import argparse, json
from qcore.reproduction import audit_reproduction_dir
p=argparse.ArgumentParser()
p.add_argument("directory")
a=p.parse_args()
report=audit_reproduction_dir(a.directory)
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["audit_status"] == "PASS" else 1)
