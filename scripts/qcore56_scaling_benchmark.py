#!/usr/bin/env python3
"""Q-CORE 5.6 scale/noise matrix for rotated surface-code memory.

Streams batches so memory use is bounded. X and Z memory circuits are sampled
independently. No parameter fitting or decoder tuning is performed on samples.
The report is descriptive finite-sample simulation evidence, not hardware evidence.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, platform, time
from pathlib import Path
import numpy as np
import stim, pymatching

DISTANCES_DEFAULT = [3, 5, 7, 9, 11, 13]
ERROR_RATES_DEFAULT = [0.001, 0.002, 0.003, 0.004, 0.005]
BASES = {"X": "surface_code:rotated_memory_x", "Z": "surface_code:rotated_memory_z"}

def wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    p = k / n
    den = 1 + z*z/n
    centre = (p + z*z/(2*n))/den
    half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/den
    return [max(0.0, centre-half), min(1.0, centre+half)]

def seed_for(base: int, basis: str, distance: int, p: float) -> int:
    token = f"{base}|{basis}|{distance}|{p:.8f}".encode()
    return int.from_bytes(hashlib.sha256(token).digest()[:4], "big") & 0x7fffffff

def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()

def run_cell(basis: str, task: str, distance: int, p: float, shots: int,
             batch_size: int, seed: int) -> dict:
    rounds = distance
    circuit = stim.Circuit.generated(
        task, distance=distance, rounds=rounds,
        after_clifford_depolarization=p,
        before_round_data_depolarization=p,
        after_reset_flip_probability=p,
        before_measure_flip_probability=p,
    )
    dem = circuit.detector_error_model(decompose_errors=True)
    decoder = pymatching.Matching.from_detector_error_model(dem)
    sampler = circuit.compile_detector_sampler(seed=seed)
    total_errors=0; total=0; batch_hashes=[]
    sample_seconds=0.0; decode_seconds=0.0
    while total < shots:
        n=min(batch_size, shots-total)
        t=time.perf_counter()
        det, obs = sampler.sample(shots=n, separate_observables=True)
        sample_seconds += time.perf_counter()-t
        # Hash the exact ordered input and labels before decoding.
        bh=hashlib.sha256()
        bh.update(np.ascontiguousarray(det).tobytes())
        bh.update(np.ascontiguousarray(obs).tobytes())
        batch_hashes.append(bh.hexdigest())
        t=time.perf_counter()
        pred=decoder.decode_batch(det)
        decode_seconds += time.perf_counter()-t
        total_errors += int(np.count_nonzero(np.any(pred != obs, axis=1)))
        total += n
    return {
        "cell_id": f"{basis}-d{distance}-p{p:.4f}",
        "basis": basis, "code_task": task, "distance": distance,
        "rounds": rounds, "physical_error_rate": p,
        "shots": total, "logical_errors": total_errors,
        "logical_error_rate": total_errors/total,
        "wilson_95": wilson(total_errors,total),
        "seed": seed, "detector_count": circuit.num_detectors,
        "observable_count": circuit.num_observables,
        "dem_sha256": hashlib.sha256(str(dem).encode()).hexdigest(),
        "batch_input_sha256": batch_hashes,
        "sampling_seconds": sample_seconds,
        "decoding_seconds": decode_seconds,
    }

def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument('--output', default='/output/qcore56')
    ap.add_argument('--shots', type=int, default=100000)
    ap.add_argument('--batch-size', type=int, default=5000)
    ap.add_argument('--distances', type=int, nargs='+', default=DISTANCES_DEFAULT)
    ap.add_argument('--error-rates', type=float, nargs='+', default=ERROR_RATES_DEFAULT)
    ap.add_argument('--seed', type=int, default=20261205)
    ap.add_argument('--bases', nargs='+', choices=['X','Z'], default=['X','Z'])
    args=ap.parse_args()
    if args.shots < 1 or args.batch_size < 1: ap.error('shots and batch-size must be positive')
    if any(d < 3 or d % 2 == 0 for d in args.distances): ap.error('distances must be odd integers >= 3')
    if any(p <= 0 or p >= 0.5 for p in args.error_rates): ap.error('error rates must be in (0, 0.5)')
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    results=[]
    started=time.perf_counter()
    for basis in args.bases:
        for p in args.error_rates:
            for d in args.distances:
                seed=seed_for(args.seed,basis,d,p)
                print(f"START basis={basis} d={d} p={p} shots={args.shots} seed={seed}",flush=True)
                row=run_cell(basis,BASES[basis],d,p,args.shots,args.batch_size,seed)
                results.append(row)
                print(f"DONE {row['cell_id']} errors={row['logical_errors']} rate={row['logical_error_rate']:.8g} decode_s={row['decoding_seconds']:.2f}",flush=True)
    # Adjacent-distance suppression ratio; no ratio is reported when denominator is zero.
    trends=[]
    for basis in args.bases:
        for p in args.error_rates:
            group=sorted([r for r in results if r['basis']==basis and r['physical_error_rate']==p],key=lambda r:r['distance'])
            for a,b in zip(group,group[1:]):
                ratio=(a['logical_error_rate']/b['logical_error_rate']) if b['logical_error_rate']>0 else None
                trends.append({"basis":basis,"physical_error_rate":p,"distance_pair":[a['distance'],b['distance']],
                               "logical_error_suppression_ratio":ratio,
                               "interpretation":"descriptive ratio only; not a threshold estimate"})
    report={
      "schema_version":"1.0", "experiment_id":"QCORE-56-SCALE-NOISE-ROBUSTNESS-001",
      "status":"PASS", "method":"Stim rotated surface-code memory + PyMatching MWPM",
      "noise_model":"Stim generated circuit-level depolarizing noise with identical p applied to after-Clifford depolarization, before-round data depolarization, reset flips and measurement flips",
      "distances":args.distances,"physical_error_rates":args.error_rates,"bases":args.bases,
      "shots_per_cell":args.shots,"batch_size":args.batch_size,"cells_completed":len(results),
      "holdout_tuning":False,"adaptive_stopping":False,"results":results,"adjacent_distance_trends":trends,
      "software":{"python":platform.python_version(),"numpy":np.__version__,"stim":stim.__version__,"pymatching":pymatching.__version__},
      "total_wall_seconds":time.perf_counter()-started,
      "scientific_limits":[
        "synthetic Stim circuit-level simulation; not quantum hardware data",
        "only the specified depolarizing noise family is tested; no biased or correlated noise claim",
        "MWPM decoder only in this phase; no decoder superiority comparison",
        "finite-sample Wilson intervals quantify binomial sampling uncertainty only",
        "zero observed logical errors do not imply zero true logical error probability",
        "distance trends are descriptive and do not estimate or establish a fault-tolerance threshold",
      ],
    }
    j=out/'qcore56_scaling_report.json'
    j.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    fields=['cell_id','basis','distance','rounds','physical_error_rate','shots','logical_errors','logical_error_rate','wilson_95','seed','detector_count','observable_count','dem_sha256','sampling_seconds','decoding_seconds']
    with (out/'qcore56_scaling_results.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in results: w.writerow({k:r[k] for k in fields})
    manifest={p.name:{'sha256':sha256(p),'bytes':p.stat().st_size} for p in [j,out/'qcore56_scaling_results.csv']}
    (out/'QCORE56_MANIFEST.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print(json.dumps({"status":"PASS","cells":len(results),"report":str(j),"wall_seconds":report['total_wall_seconds']},indent=2))
    return 0
if __name__=='__main__': raise SystemExit(main())
