"""Deterministic calibration and blind holdout comparison for repetition-code decoders."""
import random
from .decoder import syndrome_from_error, decode_weighted_map, decode_majority, logical_failure

def sample_error(probabilities,rng):
 return tuple(1 if rng.random()<p else 0 for p in probabilities)

def fit_site_error_rates(calibration_profile, calibration_shots, seed):
 """Estimate per-site rates from labelled synthetic calibration injections."""
 rng=random.Random(seed)
 counts=[0]*len(calibration_profile)
 for _ in range(calibration_shots):
  e=sample_error(calibration_profile,rng)
  for i,b in enumerate(e): counts[i]+=b
 # Jeffreys-smoothed binomial estimate; clip strictly below 0.5 for decoder contract.
 return [min(.499999,max(.000001,(c+.5)/(calibration_shots+1))) for c in counts]

def evaluate(actual_profile, decoder_probabilities, shots, seed):
 rng=random.Random(seed)
 counts={"weighted_map":0,"uniform_min_weight":0}
 for _ in range(shots):
  error=sample_error(actual_profile,rng)
  syn=syndrome_from_error(error)
  weighted=decode_weighted_map(syn,decoder_probabilities)["correction"]
  uniform=decode_majority(syn)["correction"]
  counts["weighted_map"]+=int(logical_failure(error,weighted))
  counts["uniform_min_weight"]+=int(logical_failure(error,uniform))
 return {k:{"logical_failures":v,"shots":shots,"logical_error_rate":v/shots} for k,v in counts.items()}

def run_experiment(shots=100000):
 profile=[.02,.04,.07,.11,.16,.22,.28]
 calibration_shots=50000
 fitted=fit_site_error_rates(profile,calibration_shots,20261202)
 holdout=evaluate(profile,fitted,shots,20261203)
 return {"code":"7-bit repetition memory","scope":"synthetic independent site-dependent bit-flip noise",
  "calibration_profile":profile,"fitted_site_error_rates":fitted,
  "calibration_shots":calibration_shots,"holdout_profile":profile,
  "holdout_shots":shots,"holdout":holdout,
  "warning":"Synthetic repetition-code study only; calibrated priors estimated from synthetic labelled calibration data. Not Willow data or hardware validation."}

if __name__=="__main__":
 import json
 print(json.dumps(run_experiment(),indent=2))
