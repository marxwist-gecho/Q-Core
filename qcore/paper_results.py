"""Paper-reported QEC result parser and arithmetic consistency checks.
This is not raw-data reproduction and does not infer unavailable shot counts.
"""
import json, math, re
from pathlib import Path

def parse_parenthetical(text):
    """Parse e.g. '7.72(9) × 10^-4' as estimate and final-digit uncertainty."""
    m=re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\((\d+)\)\s*[×x]\s*10\^(-?\d+)\s*",text)
    if not m: raise ValueError("unsupported uncertainty notation")
    mant=float(m.group(1)); digits=m.group(2); exponent=int(m.group(3))
    decimals=len(m.group(1).split(".")[1]) if "." in m.group(1) else 0
    scale=10.0**exponent
    estimate=mant*scale
    uncertainty=int(digits)*(10.0**(-decimals))*scale
    return {"estimate":estimate,"standard_uncertainty":uncertainty}

def relative_uncertainty(estimate, uncertainty):
    if estimate<=0 or uncertainty<0: raise ValueError("invalid estimate/uncertainty")
    return uncertainty/estimate

def validate_paper_record(p):
    required=("paper_id","title","journal","published","doi","primary_source","codes","evidence_status")
    missing=[k for k in required if not p.get(k)]
    if missing: raise ValueError("missing "+", ".join(missing))
    if len(p["codes"])<1: raise ValueError("at least one code result required")
    for c in p["codes"]:
        if c["estimate"]<=0 or c["standard_uncertainty"]<0: raise ValueError("invalid reported estimate")
        parsed=parse_parenthetical(c["reported_notation"])
        if not math.isclose(parsed["estimate"],c["estimate"],rel_tol=1e-10): raise ValueError("estimate mismatch")
        if not math.isclose(parsed["standard_uncertainty"],c["standard_uncertainty"],rel_tol=1e-10): raise ValueError("uncertainty mismatch")
    return True

def paper_report(p):
    validate_paper_record(p)
    rows=[]
    for c in p["codes"]:
        rows.append({
          "code":c["code"],"distance":c["distance"],"decoder":c["decoder"],
          "logical_error_per_cycle":c["estimate"],
          "reported_standard_uncertainty":c["standard_uncertainty"],
          "relative_uncertainty":relative_uncertainty(c["estimate"],c["standard_uncertainty"]),
          "evidence":"paper-reported; not independently recomputed from raw shots"
        })
    return {
      "paper":p["title"],"doi":p["doi"],"results":rows,
      "drift_stability_factor_reported":3.5,
      "rl_finetuning_additional_suppression_reported":0.20,
      "cross_code_ranking":"PROHIBITED: different code family, distance and decoder",
      "raw_data_reproduction":"NOT_PERFORMED",
      "mcoin_decision":"PAPER_RESULT_TRANSCRIPTION_VALIDATED_RAW_DATA_PENDING"
    }

def main(path):
 p=json.loads(Path(path).read_text(encoding="utf-8"))
 print(json.dumps(paper_report(p),indent=2))
if __name__=="__main__":
 import sys
 main(sys.argv[1])
