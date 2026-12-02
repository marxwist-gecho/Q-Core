import unittest, tempfile, zipfile, hashlib, json
from pathlib import Path
from qcore.acquire_large import disk_preflight, hashes, verify
class LargeAcquireTests(unittest.TestCase):
 def test_disk_preflight_structure(self):
  with tempfile.TemporaryDirectory() as d:
   r=disk_preflight(Path(d)/"x.zip",100,0)
   self.assertIn("sufficient",r); self.assertEqual(r["expected_archive_bytes"],100)
 def test_disk_preflight_fails_without_space(self):
  with tempfile.TemporaryDirectory() as d:
   r=disk_preflight(Path(d)/"x.zip",10**30,0)
   self.assertFalse(r["sufficient"])
 def test_hashes(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x"; p.write_bytes(b"abc")
   m,s=hashes(p); self.assertEqual(m,hashlib.md5(b"abc").hexdigest()); self.assertEqual(s,hashlib.sha256(b"abc").hexdigest())
 def test_verify_archive(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("README.md","data")
   md=hashlib.md5(p.read_bytes()).hexdigest()
   r=verify(p,{"md5":md,"reported_size_bytes":p.stat().st_size})
   self.assertEqual(r["zip_integrity"],"PASS")
 def test_bad_md5_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("a","b")
   with self.assertRaises(ValueError): verify(p,{"md5":"0"*32,"reported_size_bytes":p.stat().st_size})
 def test_bad_size_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("a","b")
   md=hashlib.md5(p.read_bytes()).hexdigest()
   with self.assertRaises(ValueError): verify(p,{"md5":md,"reported_size_bytes":p.stat().st_size+1})
 def test_path_traversal_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("../bad","x")
   md=hashlib.md5(p.read_bytes()).hexdigest()
   with self.assertRaises(ValueError): verify(p,{"md5":md,"reported_size_bytes":p.stat().st_size})
 def test_versions_distinct(self):
  v=json.loads((Path(__file__).parents[1]/"acquisition/dataset_versions.json").read_text())
  self.assertNotEqual(v[0]["doi"],v[1]["doi"])
  self.assertNotEqual(v[0]["reported_size_bytes"],v[1]["reported_size_bytes"])
 def test_drift_2_4_vs_3_5(self):
  p=json.loads((Path(__file__).parents[1]/"data/paper_results_corrected.json").read_text())
  self.assertEqual(p["drift_results"]["rl_steering_alone_stability_improvement_factor"],2.4)
  self.assertEqual(p["drift_results"]["rl_plus_complementary_decoder_steering_stability_improvement_factor"],3.5)
 def test_finetune_distinct(self):
  p=json.loads((Path(__file__).parents[1]/"data/paper_results_corrected.json").read_text())
  self.assertEqual(p["fine_tuning"]["additional_ler_suppression_approx_percent"],20)
if __name__=="__main__": unittest.main()
