"""Reproducible calculations for public, transcribed QEC decoder score tables."""
import json, math
from pathlib import Path

def wilson(successes,trials,z=1.959963984540054):
 if not isinstance(successes,int) or not isinstance(trials,int) or trials<=0 or not 0<=successes<=trials:
  raise ValueError("require integer 0 <= successes <= trials and trials > 0")
 p=successes/trials; den=1+z*z/trials
 c=(p+z*z/(2*trials))/den
 h=z*math.sqrt(p*(1-p)/trials+z*z/(4*trials*trials))/den
 return [max(0,c-h),min(1,c+h)]

def analyze_experiment(exp):
 n=exp["shots"]
 if n<=0: raise ValueError("shots must be positive")
 rows=[]
 for r in exp["results"]:
  w=r["wrong_calls"]
  if not isinstance(w,int) or not 0<=w<=n: raise ValueError("wrong_calls outside [0, shots]")
  rate=w/n
  lo,hi=wilson(w,n)
  rows.append({"decoder":r["decoder"],"training_access":r["training_access"],
   "wrong_calls":w,"shots":n,"error_rate":rate,"error_percent":100*rate,
   "wilson_95":[lo,hi],"evidence":"third-party source-reported counts; interval assumes independent Bernoulli shots"})
 return rows

def paired_relative_difference(reference,candidate):
 """Positive means candidate has fewer wrong calls than reference."""
 if reference<=0 or candidate<0: raise ValueError("invalid counts")
 return (reference-candidate)/reference

def build_report(dataset):
 results=[]
 for exp in dataset["experiments"]:
  rows=analyze_experiment(exp)
  best=min(rows,key=lambda x:x["error_rate"])
  results.append({"experiment_id":exp["id"],"distance":exp["distance"],"shots":exp["shots"],
   "split":exp["split"],"rows":rows,
   "lowest_reported_error_in_this_table":best["decoder"],
   "comparison_warning":"Do not infer universal ranking; training access and validation scope differ."})
 return {"dataset":dataset["dataset"],"scoring_source":dataset["scoring_source"],
  "experiments":results,"limitations":dataset["limitations"],
  "qcore_status":"TRANSCRIBED_PUBLIC_SCORE_AUDIT_NOT_RAW_DATA_REPRODUCTION"}

def main(path):
 d=json.loads(Path(path).read_text(encoding="utf-8"))
 print(json.dumps(build_report(d),indent=2))
if __name__=="__main__":
 import sys
 main(sys.argv[1])
