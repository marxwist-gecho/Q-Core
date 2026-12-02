"""Reproducible, fail-closed public QEC benchmark import pipeline."""
from __future__ import annotations
import argparse, csv, hashlib, json, math, re
from pathlib import Path

METRIC_UNITS={
 "logical_error_per_cycle":{"probability/cycle"},
 "logical_error_probability":{"probability"},
 "physical_error_probability":{"probability"},
 "total_variation_distance":{"TVD"},
 "decoder_latency":{"microsecond","millisecond","second"},
 "logical_operations_per_second":{"logical_ops/s"},
 "success_rate":{"probability"}
}
REQUIRED_META=("dataset_id","source_url","publisher","license","task","qec_mode","protocol_id","metric","unit","evidence_status")

def sha256_file(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
 return h.hexdigest()

def validate_metadata(m):
 missing=[k for k in REQUIRED_META if not m.get(k)]
 if missing: raise ValueError("missing metadata: "+", ".join(missing))
 if m["qec_mode"] not in {"detection","correction","memory","logical_gate","algorithm"}: raise ValueError("invalid qec_mode")
 if m["evidence_status"] not in {"IMPORTED_UNVERIFIED","HUMAN_VERIFIED"}: raise ValueError("invalid evidence_status")
 if not m["source_url"].startswith(("https://","http://")): raise ValueError("source_url must be HTTP(S)")
 allowed=METRIC_UNITS.get(m["metric"])
 if allowed is None: raise ValueError("unsupported metric; define semantics before importing")
 if m["unit"] not in allowed: raise ValueError("unit incompatible with metric")
 return True

def parse_value(raw):
 try: x=float(raw)
 except (TypeError,ValueError): raise ValueError(f"not numeric: {raw!r}")
 if not math.isfinite(x): raise ValueError("non-finite numeric value")
 return x

def normalize_rows(rows, metadata, source_file, digest):
 validate_metadata(metadata)
 normalized=[]
 for i,row in enumerate(rows,1):
  value=parse_value(row.get(metadata.get("value_column","value")))
  if metadata["metric"] in {"logical_error_per_cycle","logical_error_probability","physical_error_probability","total_variation_distance","success_rate"} and not 0<=value<=1:
   raise ValueError(f"row {i}: probability/distance must be in [0,1]")
  rec={
   "record_id":f'{metadata["dataset_id"]}:{i}',
   "dataset_id":metadata["dataset_id"],"source_file":source_file,"source_sha256":digest,
   "metric":metadata["metric"],"value":value,"unit":metadata["unit"],
   "task":metadata["task"],"qec_mode":metadata["qec_mode"],"protocol_id":metadata["protocol_id"],
   "evidence_status":metadata["evidence_status"],
   "source_url":metadata["source_url"],"publisher":metadata["publisher"],"license":metadata["license"],
   "postselection":metadata.get("postselection","unknown"),
   "device":metadata.get("device","unknown"),"noise_model":metadata.get("noise_model","unknown"),
   "decoder":metadata.get("decoder","unknown"),"notes":metadata.get("notes","")
  }
  normalized.append(rec)
 return normalized

def load_source(path, metadata_path, output_path):
 path=Path(path); meta=json.loads(Path(metadata_path).read_text(encoding="utf-8"))
 digest=sha256_file(path)
 if path.suffix.lower()==".csv":
  with path.open(newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
 elif path.suffix.lower() in {".jsonl",".ndjson"}:
  rows=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
 elif path.suffix.lower()==".json":
  obj=json.loads(path.read_text(encoding="utf-8"))
  rows=obj if isinstance(obj,list) else obj.get("records",[])
 else: raise ValueError("supported formats: CSV, JSON, JSONL; unpack archives separately")
 if not rows: raise ValueError("no records found")
 out=normalize_rows(rows,meta,path.name,digest)
 Path(output_path).write_text(json.dumps(out,indent=2),encoding="utf-8")
 return {"dataset_id":meta["dataset_id"],"rows_imported":len(out),"source_sha256":digest,
         "evidence_status":meta["evidence_status"],"output":str(output_path),
         "warning":"Import normalization is not independent source verification."}

def compare_records(a,b):
 keys=("task","qec_mode","postselection","metric","unit","protocol_id","noise_model","decoder")
 mismatches=[k for k in keys if a.get(k,"unknown")!=b.get(k,"unknown")]
 return {"comparable":not mismatches,"mismatches":mismatches}

def report(records):
 grouped={}
 for r in records: grouped.setdefault((r["metric"],r["unit"],r["task"],r["protocol_id"]),[]).append(r)
 return [{"group":{"metric":k[0],"unit":k[1],"task":k[2],"protocol_id":k[3]},
          "n":len(v),"mean":sum(x["value"] for x in v)/len(v),
          "evidence_statuses":sorted(set(x["evidence_status"] for x in v)),
          "interpretation":"descriptive only; imported records are not automatically verified"} for k,v in sorted(grouped.items())]

def main():
 p=argparse.ArgumentParser()
 sub=p.add_subparsers(dest="cmd",required=True)
 i=sub.add_parser("import"); i.add_argument("source"); i.add_argument("metadata"); i.add_argument("output")
 r=sub.add_parser("report"); r.add_argument("records")
 args=p.parse_args()
 if args.cmd=="import": print(json.dumps(load_source(args.source,args.metadata,args.output),indent=2))
 else: print(json.dumps(report(json.loads(Path(args.records).read_text())),indent=2))
if __name__=="__main__": main()
