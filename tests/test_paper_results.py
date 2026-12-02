import unittest, json, math
from pathlib import Path
from qcore.paper_results import parse_parenthetical, validate_paper_record, paper_report

class PaperResultTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=json.loads((Path(__file__).parents[1]/"data/paper_results.json").read_text())
 def test_surface_notation(self):
  r=parse_parenthetical("7.72(9) × 10^-4")
  self.assertAlmostEqual(r["estimate"],7.72e-4)
  self.assertAlmostEqual(r["standard_uncertainty"],.09e-4)
 def test_colour_notation(self):
  r=parse_parenthetical("8.19(14) × 10^-3")
  self.assertAlmostEqual(r["estimate"],8.19e-3)
  self.assertAlmostEqual(r["standard_uncertainty"],.14e-3)
 def test_invalid_notation_rejected(self):
  with self.assertRaises(ValueError): parse_parenthetical("7.72 +/- .09")
 def test_paper_record_valid(self): self.assertTrue(validate_paper_record(self.p))
 def test_estimate_tamper_detected(self):
  import copy
  p=copy.deepcopy(self.p); p["codes"][0]["estimate"]=1e-3
  with self.assertRaises(ValueError): validate_paper_record(p)
 def test_uncertainty_tamper_detected(self):
  import copy
  p=copy.deepcopy(self.p); p["codes"][1]["standard_uncertainty"]=1e-4
  with self.assertRaises(ValueError): validate_paper_record(p)
 def test_no_cross_code_ranking(self):
  r=paper_report(self.p)
  self.assertTrue(r["cross_code_ranking"].startswith("PROHIBITED"))
 def test_raw_data_not_claimed(self):
  self.assertEqual(paper_report(self.p)["raw_data_reproduction"],"NOT_PERFORMED")
 def test_drift_factor_reported(self):
  self.assertEqual(paper_report(self.p)["drift_stability_factor_reported"],3.5)
 def test_finetuning_reported(self):
  self.assertEqual(paper_report(self.p)["rl_finetuning_additional_suppression_reported"],.20)
if __name__=="__main__": unittest.main()
