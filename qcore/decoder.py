"""Weighted maximum-likelihood decoder for odd-length repetition memory.

This is a classical binary-code research baseline, not a surface-code decoder.
For each syndrome, there are two complementary error chains. The decoder scores
both using independent, site-dependent Bernoulli priors and returns the lower
negative-log-likelihood chain.
"""
import math

def syndrome_from_error(error):
 if len(error)<3 or len(error)%2==0: raise ValueError("code length must be odd and >=3")
 return tuple(error[i]^error[i+1] for i in range(len(error)-1))

def chain_from_syndrome(syndrome, first_bit):
 if first_bit not in (0,1): raise ValueError("first_bit must be 0 or 1")
 e=[first_bit]
 for s in syndrome: e.append(e[-1]^int(s))
 return tuple(e)

def nll(error, probabilities):
 if len(error)!=len(probabilities): raise ValueError("length mismatch")
 score=0.0
 for bit,p in zip(error,probabilities):
  if not 0<p<0.5: raise ValueError("each error probability must be in (0, 0.5)")
  score += -math.log(p if bit else 1-p)
 return score

def decode_weighted_map(syndrome, probabilities):
 n=len(probabilities)
 if n<3 or n%2==0 or len(syndrome)!=n-1: raise ValueError("invalid code/syndrome dimensions")
 if any(int(x) not in (0,1) for x in syndrome): raise ValueError("syndrome must be binary")
 a=chain_from_syndrome(syndrome,0)
 b=chain_from_syndrome(syndrome,1)
 sa=nll(a,probabilities); sb=nll(b,probabilities)
 # Tie-break to the lower Hamming-weight chain, then lexicographic.
 if sa<sb: chosen=a
 elif sb<sa: chosen=b
 else: chosen=min((a,b),key=lambda x:(sum(x),x))
 return {"correction":chosen,"candidate_scores":[sa,sb],"decoder":"weighted_map"}

def decode_majority(syndrome):
 n=len(syndrome)+1
 a=chain_from_syndrome(syndrome,0); b=chain_from_syndrome(syndrome,1)
 chosen=min((a,b),key=lambda x:(sum(x),x))
 return {"correction":chosen,"decoder":"uniform_min_weight"}

def logical_failure(actual_error, correction):
 if len(actual_error)!=len(correction): raise ValueError("length mismatch")
 residual=tuple(a^b for a,b in zip(actual_error,correction))
 if any(residual[i]^residual[i+1] for i in range(len(residual)-1)):
  raise ValueError("correction does not match syndrome")
 return sum(residual)%2==1

def exact_success_probability(probabilities, decoder):
 """Enumerate all 2^n independent error patterns; small n only."""
 n=len(probabilities)
 if n>20: raise ValueError("exact enumeration limited to n<=20")
 total=0.0
 for mask in range(1<<n):
  e=tuple((mask>>i)&1 for i in range(n))
  prob=1.0
  for bit,p in zip(e,probabilities): prob*=p if bit else (1-p)
  syn=syndrome_from_error(e)
  correction=decoder(syn)["correction"]
  if not logical_failure(e,correction): total+=prob
 return total
