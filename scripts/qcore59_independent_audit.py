#!/usr/bin/env python3
"""Q-CORE 5.9 independent audit of Q-CORE 5.8 finite-size evidence."""
import argparse, csv, hashlib, json, math
from pathlib import Path
import numpy as np

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def wilson(k,n):
    z=1.959963984540054; ph=k/n; den=1+z*z/n
    c=(ph+z*z/(2*n))/den; h=z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/den
    return [max(0.,c-h),min(1.,c+h)]
def roots(grid,a,b,tol=1e-15):
    """Independent root finder; exact-zero plateaus collapse to their midpoint."""
    d=np.asarray(b,float)-np.asarray(a,float); out=[]; i=0
    while i<len(grid):
        if abs(d[i])<=tol:
            j=i
            while j+1<len(grid) and abs(d[j+1])<=tol: j+=1
            out.append(float((grid[i]+grid[j])/2)); i=j+1; continue
        if i+1<len(grid) and d[i]*d[i+1]<0:
            out.append(float(grid[i]-d[i]*(grid[i+1]-grid[i])/(d[i+1]-d[i])))
        i+=1
    return sorted(set(out))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="output/qcore58")
    ap.add_argument("--output",default="output/qcore59_audit")
    ap.add_argument("--bootstrap",type=int,default=2000)
    ap.add_argument("--seed",type=int,default=20261209)
    a=ap.parse_args()
    if a.bootstrap<100: ap.error("bootstrap must be at least 100")
    src=Path(a.input); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    cp=src/"qcore58_results.csv"; rp=src/"qcore58_finite_size_report.json"; mp=src/"QCORE58_MANIFEST.json"
    for p in (cp,rp,mp):
        if not p.is_file(): raise SystemExit(f"Missing evidence: {p}")
    for name,m in json.loads(mp.read_text()).items():
        p=src/name
        if not p.is_file() or p.stat().st_size!=m["bytes"] or sha(p)!=m["sha256"]:
            raise SystemExit(f"Integrity failure: {name}")
    report=json.loads(rp.read_text())
    with cp.open(newline="") as f: rows=list(csv.DictReader(f))
    ds=report["distances"]; grid=report["physical_error_grid"]; bases=report["bases"]
    expected={(b,d,float(p)) for b in bases for d in ds for p in grid}
    observed={(r["basis"],int(r["distance"]),float(r["physical_error_rate"])) for r in rows}
    issues=[]
    if observed!=expected: issues.append("Cell matrix mismatch")
    if len(rows)!=len(observed): issues.append("Duplicate cells")
    grouped={}
    for r in rows:
        n=int(r["shots"]); k=int(r["logical_errors"]); rate=float(r["logical_error_rate"])
        if n<1 or not 0<=k<=n or abs(rate-k/n)>1e-12:
            issues.append("Count/rate invariant failure"); break
        if max(abs(x-y) for x,y in zip(json.loads(r["wilson_95"]),wilson(k,n)))>1e-10:
            issues.append("Wilson interval mismatch"); break
        grouped[(r["basis"],int(r["distance"]),float(r["physical_error_rate"]))]=(k,n,rate)
    rng=np.random.default_rng(a.seed); pair_results=[]; fit_sensitivity={}
    for basis in bases:
        pts=[]
        for d1,d2 in zip(ds,ds[1:]):
            aa=[grouped[(basis,d1,float(p))][2] for p in grid]
            bb=[grouped[(basis,d2,float(p))][2] for p in grid]
            rr=roots(grid,aa,bb)
            source=next((x["observed_crossings"] for x in report["adjacent_distance_crossings"]
                         if x["basis"]==basis and x["distance_pair"]==[d1,d2]),[])
            if len(rr)!=len(source): issues.append(f"Crossing count mismatch {basis} {d1}-{d2}")
            elif rr and max(abs(x-y) for x,y in zip(rr,source))>1e-10:
                issues.append(f"Crossing location mismatch {basis} {d1}-{d2}")
            support=[[] for _ in rr]
            for _ in range(a.bootstrap):
                ba=[]; bc=[]
                for p in grid:
                    k,n,_=grouped[(basis,d1,float(p))]
                    ba.append(rng.binomial(n,k/n)/n)
                    k,n,_=grouped[(basis,d2,float(p))]
                    bc.append(rng.binomial(n,k/n)/n)
                boot_roots=roots(grid,ba,bc)
                # At most one nearest bootstrap root is assigned to each observed
                # root per replicate, so support_fraction cannot exceed 1.
                for ix, observed_root in enumerate(rr):
                    if boot_roots:
                        nearest=min(boot_roots,key=lambda x:abs(x-observed_root))
                        neighbour_gaps=[abs(observed_root-rr[j]) for j in range(len(rr)) if j!=ix]
                        separation=min(neighbour_gaps) if neighbour_gaps else (grid[1]-grid[0])
                        match_tolerance=min((grid[1]-grid[0])/2, separation/2)
                        if abs(nearest-observed_root)<=match_tolerance:
                            support[ix].append(nearest)
            stats=[]
            for ix,x in enumerate(rr):
                v=support[ix]; q=np.quantile(v,[.025,.5,.975]).tolist() if v else [None,None,None]
                stats.append({"root":x,"bootstrap_support":len(v),
                              "support_fraction":len(v)/a.bootstrap,
                              "ci95":[q[0],q[2]]})
            pair_results.append({"basis":basis,"distance_pair":[d1,d2],
                "crossings":rr,"multiple_crossing":len(rr)>1,
                "grid_edge":any(abs(x-grid[0])<1e-12 or abs(x-grid[-1])<1e-12 for x in rr),
                "bootstrap_roots":stats})
            if rr: pts.append(((d1+d2)/2,rr))
        variants=[]
        for mode in ("lowest","median","all"):
            xx=[]; yy=[]
            for d,rr in pts:
                chosen=rr if mode=="all" else [min(rr) if mode=="lowest" else float(np.median(rr))]
                xx += [1/d]*len(chosen); yy += chosen
            models=[]
            for power in (1,2):
                if len(xx)>=3:
                    x=np.asarray(xx)**power; y=np.asarray(yy); slope,inter=np.polyfit(x,y,1)
                    models.append({"model":f"p_inf+a/d^{power}","p_infinity":float(inter),
                        "rmse":float(np.sqrt(np.mean((y-(inter+slope*x))**2))),"points":len(y)})
                else: models.append({"model":f"p_inf+a/d^{power}","status":"INSUFFICIENT_POINTS"})
            variants.append({"root_strategy":mode,"models":models})
        fit_sensitivity[basis]=variants
    loo=[]
    for basis in bases:
        for d1,d2 in zip(ds,ds[1:]):
            aa=[grouped[(basis,d1,float(p))][2] for p in grid]
            bb=[grouped[(basis,d2,float(p))][2] for p in grid]
            cases=[]
            for ix,p in enumerate(grid):
                g=grid[:ix]+grid[ix+1:]
                cases.append({"omitted_rate":p,"roots":roots(g,aa[:ix]+aa[ix+1:],bb[:ix]+bb[ix+1:])})
            loo.append({"basis":basis,"pair":[d1,d2],"leave_one_grid_rate_out":cases})
    result={"audit_id":"QCORE-59-INDEPENDENT-AUDIT-001",
        "status":"PASS" if not issues else "FAIL",
        "source_experiment":report.get("experiment_id"),
        "source_hashes":{"manifest":sha(mp),"csv":sha(cp),"report":sha(rp)},
        "matrix":{"rows":len(rows),"unique_cells":len(observed),"expected_cells":len(expected),
                  "shots":sum(int(x["shots"]) for x in rows)},
        "issues":issues,"crossing_analysis":pair_results,
        "finite_size_fit_sensitivity":fit_sensitivity,"grid_sensitivity":loo,
        "limits":["Independent analysis implementation, not an independent Stim/PyMatching simulation.",
          "Bootstrap uncertainty is conditional on observed counts and the specified model.",
          "Finite-size extrapolations remain descriptive; no asymptotic or hardware threshold is established."]}
    op=out/"QCORE59_INDEPENDENT_AUDIT.json"
    op.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    summary={"audit_id":result["audit_id"],"status":result["status"],
        "cells":len(observed),"shots":result["matrix"]["shots"],
        "multiple_crossing_pairs":[x for x in pair_results if x["multiple_crossing"]],"issues":issues}
    sp=out/"QCORE59_AUDIT_SUMMARY.json"; sp.write_text(json.dumps(summary,indent=2)+"\n")
    m={p.name:{"bytes":p.stat().st_size,"sha256":sha(p)} for p in (op,sp)}
    (out/"QCORE59_AUDIT_MANIFEST.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    print(json.dumps(summary,indent=2))
    if issues: raise SystemExit(1)
if __name__=="__main__": main()
