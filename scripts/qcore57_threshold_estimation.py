#!/usr/bin/env python3
"""Q-CORE 5.7 threshold-crossing estimation with a separated confirmation scan.

Primary estimator: adjacent-distance crossings of logical-error-rate curves.
Uncertainty: parametric binomial bootstrap from per-cell error counts.
Exploration selects a narrow confirmation grid; confirmation uses fresh seeds.
This is a finite-size, decoder- and noise-model-specific estimate, not a universal
or hardware threshold. No fit is promoted if crossings are absent or unstable.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, platform, time
from pathlib import Path
import numpy as np
import stim, pymatching

DISTANCES = [3, 5, 7, 9, 11, 13]
BASES = {"X": "surface_code:rotated_memory_x", "Z": "surface_code:rotated_memory_z"}
EXPLORE_P = [0.004,0.006,0.008,0.010,0.012,0.014,0.016,0.018,0.020]
BOOTSTRAPS = 2000

def seed_for(base: int, phase: str, basis: str, d: int, p: float) -> int:
    raw=f"{base}|{phase}|{basis}|{d}|{p:.8f}".encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:4],"big") & 0x7fffffff

def wilson(k:int,n:int,z:float=1.959963984540054)->list[float]:
    phat=k/n; den=1+z*z/n
    c=(phat+z*z/(2*n))/den
    h=z*math.sqrt(phat*(1-phat)/n+z*z/(4*n*n))/den
    return [max(0,c-h),min(1,c+h)]

def sha(path:Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def sample_cell(basis:str,d:int,p:float,shots:int,batch:int,seed:int)->dict:
    task=BASES[basis]
    circuit=stim.Circuit.generated(task,distance=d,rounds=d,
        after_clifford_depolarization=p,
        before_round_data_depolarization=p,
        after_reset_flip_probability=p,
        before_measure_flip_probability=p)
    dem=circuit.detector_error_model(decompose_errors=True)
    decoder=pymatching.Matching.from_detector_error_model(dem)
    sampler=circuit.compile_detector_sampler(seed=seed)
    errors=0; done=0; sample_s=0.; decode_s=0.
    while done<shots:
        n=min(batch,shots-done)
        t=time.perf_counter()
        det,obs=sampler.sample(shots=n,separate_observables=True)
        sample_s += time.perf_counter()-t
        t=time.perf_counter()
        pred=decoder.decode_batch(det)
        decode_s += time.perf_counter()-t
        errors += int(np.count_nonzero(np.any(pred!=obs,axis=1)))
        done += n
    return {"basis":basis,"distance":d,"physical_error_rate":p,"shots":done,
        "logical_errors":errors,"logical_error_rate":errors/done,
        "wilson_95":wilson(errors,done),"seed":seed,
        "detector_count":circuit.num_detectors,"observable_count":circuit.num_observables,
        "dem_sha256":hashlib.sha256(str(dem).encode()).hexdigest(),
        "sampling_seconds":sample_s,"decoding_seconds":decode_s}

def crossing(ps:list[float], low_rates:list[float], high_rates:list[float]):
    """Return all linear sign-change crossings for high-distance minus low-distance."""
    diff=np.asarray(high_rates,dtype=float)-np.asarray(low_rates,dtype=float)
    out=[]
    for i in range(len(ps)-1):
        a,b=float(diff[i]),float(diff[i+1])
        if a==0:
            out.append(float(ps[i]))
        elif a*b<0:
            out.append(float(ps[i] + (0-a)*(ps[i+1]-ps[i])/(b-a)))
    if diff[-1]==0: out.append(float(ps[-1]))
    return sorted(set(out))

def crossing_bootstrap(ps, low, high, nboot, rng):
    n=int(low["shots"][0])
    low_k=np.asarray(low["errors"],dtype=int); high_k=np.asarray(high["errors"],dtype=int)
    low_n=np.asarray(low["shots"],dtype=int); high_n=np.asarray(high["shots"],dtype=int)
    estimates=[]; any_cross=0
    for _ in range(nboot):
        lk=rng.binomial(low_n,low_k/low_n)
        hk=rng.binomial(high_n,high_k/high_n)
        c=crossing(ps,(lk/low_n).tolist(),(hk/high_n).tolist())
        if c:
            any_cross+=1
            # Keep crossing nearest the observed central crossing.
            observed=crossing(ps,(low_k/low_n).tolist(),(high_k/high_n).tolist())
            if observed: estimates.append(min(c,key=lambda x:abs(x-observed[0])))
    if estimates:
        lo,med,hi=np.quantile(estimates,[.025,.5,.975]).tolist()
    else: lo=med=hi=None
    return {"bootstrap_crossing_fraction":any_cross/nboot,
            "bootstrap_ci95":[lo,hi],"bootstrap_median":med,
            "bootstrap_valid":len(estimates)}

def analyse_phase(rows:list[dict],nboot:int,seed:int)->dict:
    pgrid=sorted({r["physical_error_rate"] for r in rows})
    pairs=[]
    rng=np.random.default_rng(seed)
    for basis in BASES:
        for d0,d1 in zip(DISTANCES,DISTANCES[1:]):
            lo=[next(r for r in rows if r["basis"]==basis and r["distance"]==d0 and r["physical_error_rate"]==p) for p in pgrid]
            hi=[next(r for r in rows if r["basis"]==basis and r["distance"]==d1 and r["physical_error_rate"]==p) for p in pgrid]
            observed=crossing(pgrid,[r["logical_error_rate"] for r in lo],[r["logical_error_rate"] for r in hi])
            item={"basis":basis,"distance_pair":[d0,d1],"observed_crossings":observed}
            if observed:
                # The first crossing is the primary branch; all crossings remain visible.
                boot=crossing_bootstrap(pgrid,
                    {"errors":[r["logical_errors"] for r in lo],"shots":[r["shots"] for r in lo]},
                    {"errors":[r["logical_errors"] for r in hi],"shots":[r["shots"] for r in hi]},
                    nboot,rng)
                item.update(boot)
                item["primary_crossing"]=observed[0]
            else:
                item.update({"bootstrap_crossing_fraction":0.0,"bootstrap_ci95":[None,None],
                             "bootstrap_median":None,"bootstrap_valid":0,"primary_crossing":None})
            pairs.append(item)
    return {"physical_error_grid":pgrid,"adjacent_distance_crossings":pairs}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",default="/output/qcore57")
    ap.add_argument("--explore-shots",type=int,default=50000)
    ap.add_argument("--confirm-shots",type=int,default=100000)
    ap.add_argument("--batch-size",type=int,default=5000)
    ap.add_argument("--bootstrap",type=int,default=BOOTSTRAPS)
    ap.add_argument("--seed",type=int,default=20261207)
    args=ap.parse_args()
    if min(args.explore_shots,args.confirm_shots,args.batch_size,args.bootstrap)<1:
        ap.error("shots, batch-size and bootstrap must be positive")
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    phases={}
    for phase,grid,shots in [("exploratory",EXPLORE_P,args.explore_shots)]:
        rows=[]
        for basis in BASES:
            for p in grid:
                for d in DISTANCES:
                    sd=seed_for(args.seed,phase,basis,d,p)
                    print(f"START {phase} {basis} d={d} p={p:.4f} shots={shots}",flush=True)
                    r=sample_cell(basis,d,p,shots,args.batch_size,sd); r["phase"]=phase
                    rows.append(r)
                    print(f"DONE {basis}-d{d}-p{p:.4f} errors={r['logical_errors']}",flush=True)
        phases[phase]={"results":rows,"analysis":analyse_phase(rows,args.bootstrap,args.seed+1)}
    # Select a confirmation centre only from exploratory crossings with stable bootstrap support.
    valid=[]
    for item in phases["exploratory"]["analysis"]["adjacent_distance_crossings"]:
        if item["primary_crossing"] is not None and item["bootstrap_crossing_fraction"]>=0.70:
            valid.append(item["primary_crossing"])
    if valid:
        centre=float(np.median(valid))
        # Fixed, predeclared-width confirmation grid, independent seeds.
        confirm_grid=[round(float(x),6) for x in np.linspace(max(0.001,centre-0.0025),min(0.05,centre+0.0025),11)]
        rows=[]
        for basis in BASES:
            for p in confirm_grid:
                for d in DISTANCES:
                    sd=seed_for(args.seed,"confirmatory",basis,d,p)
                    print(f"START confirmatory {basis} d={d} p={p:.6f} shots={args.confirm_shots}",flush=True)
                    r=sample_cell(basis,d,p,args.confirm_shots,args.batch_size,sd); r["phase"]="confirmatory"
                    rows.append(r)
                    print(f"DONE {basis}-d{d}-p{p:.6f} errors={r['logical_errors']}",flush=True)
        phases["confirmatory"]={"results":rows,
            "analysis":analyse_phase(rows,args.bootstrap,args.seed+2),
            "grid_selection":{"rule":"median of exploratory adjacent-distance crossings with bootstrap crossing fraction >= 0.70",
                              "exploratory_crossing_count":len(valid),"centre":centre,
                              "half_width":0.0025,"points":11,
                              "fresh_independent_seeds":True}}
    else:
        phases["confirmatory"]={"status":"NOT_RUN",
            "reason":"No exploratory adjacent-distance crossing had bootstrap crossing fraction >= 0.70; no confirmatory threshold is reported."}
    allrows=[r for phase in phases.values() if isinstance(phase,dict) for r in phase.get("results",[])]
    report={"schema_version":"1.0","experiment_id":"QCORE-57-THRESHOLD-ESTIMATION-001",
      "status":"EXECUTED","method":"adjacent-distance logical-error curve crossings with parametric binomial bootstrap",
      "code_family":"Stim rotated surface-code memory","decoder":"PyMatching MWPM",
      "noise_model":"same circuit-level depolarizing model as Q-CORE 5.6; equal p for after-Clifford depolarization, before-round data depolarization, reset flips and measurement flips",
      "distances":DISTANCES,"bases":list(BASES),"exploratory_grid":EXPLORE_P,
      "exploratory_shots_per_cell":args.explore_shots,"confirmatory_shots_per_cell":args.confirm_shots,
      "bootstrap_replicates_per_pair":args.bootstrap,"phases":phases,
      "software":{"python":platform.python_version(),"numpy":np.__version__,"stim":stim.__version__,"pymatching":pymatching.__version__},
      "total_wall_seconds":time.perf_counter()-start,
      "interpretation_limits":[
        "threshold estimate is specific to this code family, circuit-level noise model, decoder and logical-error metric",
        "finite-size adjacent-distance crossings can drift with distance; they are not automatically the asymptotic threshold",
        "bootstrap intervals quantify sampling uncertainty conditional on the chosen grid and model, not systematic model uncertainty",
        "if exploratory crossings are unstable or absent, the protocol withholds a confirmatory estimate",
        "no hardware validation, universal threshold, quantum advantage or decoder superiority is claimed",
        "the confirmation grid is selected by a documented exploratory stage and uses independent seeds",
      ]}
    j=out/"qcore57_threshold_report.json"
    j.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    fields=["phase","basis","distance","physical_error_rate","shots","logical_errors","logical_error_rate","wilson_95","seed","detector_count","observable_count","dem_sha256","sampling_seconds","decoding_seconds"]
    with (out/"qcore57_threshold_results.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in allrows:w.writerow({k:r[k] for k in fields})
    manifest={p.name:{"sha256":sha(p),"bytes":p.stat().st_size} for p in [j,out/"qcore57_threshold_results.csv"]}
    (out/"QCORE57_MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"status":"EXECUTED","exploratory_cells":len(phases["exploratory"]["results"]),
       "confirmatory_status":phases["confirmatory"].get("status","EXECUTED"),
       "total_cells":len(allrows),"wall_seconds":report["total_wall_seconds"]},indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
