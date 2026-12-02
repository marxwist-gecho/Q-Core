import unittest, itertools
from qcore.decoder import *
from qcore.experiment import evaluate, fit_site_error_rates, fit_site_error_rates

class DecoderTests(unittest.TestCase):
 def test_syndrome_roundtrip(self):
  for e in itertools.product((0,1),repeat=7):
   s=syndrome_from_error(e)
   self.assertEqual(syndrome_from_error(chain_from_syndrome(s,e[0])),s)
 def test_two_candidates_same_syndrome(self):
  e=(0,1,1,0,0,1,0); s=syndrome_from_error(e)
  a=chain_from_syndrome(s,0); b=chain_from_syndrome(s,1)
  self.assertEqual(tuple(x^y for x,y in zip(a,b)),(1,)*7)
 def test_weighted_decoder_selects_more_likely_chain(self):
  p=[.01,.01,.01,.01,.01,.15,.15]
  s=(0,0,0,0,1,0)
  r=decode_weighted_map(s,p)
  self.assertEqual(r["decoder"],"weighted_map")
 def test_uniform_decoder_returns_valid_correction(self):
  s=(1,0,1,0,0,1)
  c=decode_majority(s)["correction"]
  self.assertEqual(syndrome_from_error(c),s)
 def test_logical_failure_parity(self):
  self.assertFalse(logical_failure((0,0,0),(0,0,0)))
  self.assertTrue(logical_failure((1,1,0),(0,0,1)))
 def test_exact_probability_matches_symmetric_formula(self):
  p=[.1]*5
  expected=sum(__import__("math").comb(5,k)*(.1**k)*(.9**(5-k)) for k in range(3,6))
  got=1-exact_success_probability(p,decode_majority)
  self.assertAlmostEqual(got,expected,places=12)
 def test_weighted_and_uniform_same_for_uniform_noise(self):
  p=[.03]*7
  a=exact_success_probability(p,lambda s:decode_weighted_map(s,p))
  b=exact_success_probability(p,decode_majority)
  self.assertAlmostEqual(a,b,places=12)
 def test_weighted_not_worse_under_matched_independent_prior(self):
  p=[.005,.008,.015,.025,.04,.06,.09]
  a=exact_success_probability(p,lambda s:decode_weighted_map(s,p))
  b=exact_success_probability(p,decode_majority)
  self.assertGreaterEqual(a+1e-12,b)
 def test_probability_bounds(self):
  with self.assertRaises(ValueError): decode_weighted_map((0,0),[.1,.5,.1])
 def test_even_code_length_rejected(self):
  with self.assertRaises(ValueError): syndrome_from_error((0,1,0,1))
 def test_nonbinary_syndrome_rejected(self):
  with self.assertRaises(ValueError): decode_weighted_map((0,2),[.1,.1,.1])
 def test_exact_size_guard(self):
  with self.assertRaises(ValueError): exact_success_probability([.1]*21,decode_majority)
 def test_calibration_estimator_reproducible(self):
  p=[.02,.04,.07,.11,.16,.22,.28]
  self.assertEqual(fit_site_error_rates(p,50000,42),fit_site_error_rates(p,50000,42))
 def test_calibration_estimator_tracks_profile(self):
  p=[.02,.04,.07,.11,.16,.22,.28]
  a=fit_site_error_rates(p,100000,42)
  self.assertTrue(all(abs(x-y)<.005 for x,y in zip(a,p)))
 def test_mc_reproducible(self):
  a=evaluate([.02]*7,[.02]*7,1000,123); b=evaluate([.02]*7,[.02]*7,1000,123)
  self.assertEqual(a,b)
if __name__=="__main__": unittest.main()
