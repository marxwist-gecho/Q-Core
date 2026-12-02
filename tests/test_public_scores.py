import unittest,json
from pathlib import Path
from qcore.public_scores import wilson, analyze_experiment, build_report, paired_relative_difference
class PublicScoreTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.data=json.loads((Path(__file__).parents[1]/"data/public_decoder_scores.json").read_text())
 def test_wilson_contains_point(self):
  lo,hi=wilson(100,1000); self.assertLess(lo,.1); self.assertGreater(hi,.1)
 def test_invalid_counts(self):
  with self.assertRaises(ValueError): wilson(11,10)
 def test_d3_all_validation_count(self):
  exp=self.data["experiments"][0]
  self.assertEqual(exp["shots"],1440000)
  self.assertEqual(len(analyze_experiment(exp)),6)
 def test_d5_same_shot_count(self):
  exp=self.data["experiments"][1]
  self.assertEqual(exp["shots"],9600)
  self.assertEqual(sum(r["wrong_calls"] for r in exp["results"])>0,True)
 def test_error_rate_computed(self):
  row=analyze_experiment(self.data["experiments"][0])[0]
  self.assertAlmostEqual(row["error_rate"],355369/1440000)
 def test_training_access_retained(self):
  row=analyze_experiment(self.data["experiments"][1])[0]
  self.assertEqual(row["training_access"],"trained_on_chip")
 def test_relative_difference(self):
  self.assertAlmostEqual(paired_relative_difference(1154,1097),(1154-1097)/1154)
 def test_negative_counts_rejected(self):
  d={"shots":10,"results":[{"decoder":"x","wrong_calls":-1,"training_access":"x"}]}
  with self.assertRaises(ValueError): analyze_experiment(d)
 def test_no_raw_reproduction_claim(self):
  self.assertEqual(build_report(self.data)["qcore_status"],"TRANSCRIBED_PUBLIC_SCORE_AUDIT_NOT_RAW_DATA_REPRODUCTION")
 def test_table_stratification(self):
  r=build_report(self.data)
  self.assertEqual([x["experiment_id"] for x in r["experiments"]],["WILLOW-2026-D3-VAL","WILLOW-2026-D5-VAL-SAMPLE"])
if __name__=="__main__": unittest.main()
