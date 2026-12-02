"""Q-CORE v3.4 evidence-integrity and comparability gates."""
import json, math, sys
from pathlib import Path

ALLOWED_STATUS={"VERIFIED","QUALITATIVE_ONLY","QUARANTINED"}
ALLOWED_EVIDENCE={"E0","E1","E2","E3","E4"}
REQUIRED=("record_id","status","platform","device","logical_task","qec_mode","postselection",
          "metric","unit","protocol_id","evidence_level","source_url","source_type",
          "primary_source_verified","raw_observations_available")

def validate_record(r):
    missing=[k for k in REQUIRED if k not in r]
    if missing: raise ValueError("missing fields: "+", ".join(missing))
    if r["status"] not in ALLOWED_STATUS: raise ValueError("invalid status")
    if r["evidence_level"] not in ALLOWED_EVIDENCE: raise ValueError("invalid evidence level")
    if r["qec_mode"] not in {"detection","correction","memory","logical_gate","algorithm"}:
        raise ValueError("invalid qec_mode")
    if not isinstance(r["primary_source_verified"],bool) or not isinstance(r["raw_observations_available"],bool):
        raise ValueError("verification flags must be booleans")
    if r["status"]=="VERIFIED":
        if not r["primary_source_verified"]: raise ValueError("VERIFIED requires primary-source verification")
        if not r["source_url"].startswith(("https://","http://")): raise ValueError("VERIFIED requires source URL")
        if not r["protocol_id"] or r["protocol_id"]=="UNVERIFIED": raise ValueError("VERIFIED requires protocol ID")
        if not r["raw_observations_available"]: raise ValueError("VERIFIED quantitative records require raw observations")
    for k in ("logical_error","physical_error"):
        if k in r and (not isinstance(r[k],(int,float)) or not math.isfinite(r[k]) or not 0<=r[k]<=1):
            raise ValueError(k+" must be a finite probability in [0,1]")
    if "successes" in r or "trials" in r:
        if not r.get("raw_observations_available"): raise ValueError("success/trial counts require raw observations")
        n=r.get("trials"); s=r.get("successes")
        if not isinstance(n,int) or not isinstance(s,int) or n<=0 or not 0<=s<=n:
            raise ValueError("invalid binomial counts")
    return True

def wilson_interval(successes,trials,z=1.959963984540054):
    if not isinstance(successes,int) or not isinstance(trials,int) or trials<=0 or not 0<=successes<=trials:
        raise ValueError("require integer 0 <= successes <= trials and trials > 0")
    p=successes/trials; den=1+z*z/trials
    c=(p+z*z/(2*trials))/den
    h=z*math.sqrt(p*(1-p)/trials+z*z/(4*trials*trials))/den
    return [max(0,c-h),min(1,c+h)]

def comparability(a,b):
    keys=("logical_task","qec_mode","postselection","metric","unit","protocol_id")
    mismatch=[k for k in keys if a.get(k)!=b.get(k)]
    return {"comparable":not mismatch,"mismatches":mismatch,
            "rule":"No pooled ranking if any required protocol field differs."}

def qualification(r):
    validate_record(r)
    if r["status"]=="QUARANTINED": return {"record_id":r["record_id"],"eligible":False,"reason":"QUARANTINED"}
    if r["status"]=="QUALITATIVE_ONLY": return {"record_id":r["record_id"],"eligible":False,"reason":"QUALITATIVE_ONLY: report narrative only; no quantitative leaderboard"}
    if not r["primary_source_verified"]: return {"record_id":r["record_id"],"eligible":False,"reason":"PRIMARY_SOURCE_UNVERIFIED"}
    if not r["raw_observations_available"]: return {"record_id":r["record_id"],"eligible":False,"reason":"RAW_OBSERVATIONS_UNAVAILABLE"}
    return {"record_id":r["record_id"],"eligible":True,"reason":"PASS_TO_HUMAN_REVIEW"}

def analyze(records):
    out=[]
    for r in records:
        q=qualification(r)
        row={"record_id":r["record_id"],"status":r["status"],"qualification":q}
        if q["eligible"]:
            if "successes" in r:
                row["success_rate"]=r["successes"]/r["trials"]
                row["success_rate_wilson_95"]=wilson_interval(r["successes"],r["trials"])
            if "physical_error" in r and "logical_error" in r and r["logical_error"]>0:
                row["improvement_factor"]=r["physical_error"]/r["logical_error"]
        out.append(row)
    return out

def main(path):
    records=json.loads(Path(path).read_text(encoding="utf-8"))
    print(json.dumps(analyze(records),indent=2))
if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("Usage: python -m qcore.benchmark data/benchmark_records.json")
    main(sys.argv[1])
