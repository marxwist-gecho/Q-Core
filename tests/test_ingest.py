import unittest, tempfile, json, hashlib
from pathlib import Path
from qcore.ingest import validate_metadata, normalize_rows, compare_records, report, sha256_file

META=json.loads((Path(__file__).parents[1]/"imports/metadata_template.json").read_text())
class PipelineTests(unittest.TestCase):
 def test_metadata_valid(self): self.assertTrue(validate_metadata(META))
 def test_missing_source_metadata_rejected(self):
  m=dict(META); m.pop("source_url")
  with self.assertRaises(ValueError): validate_metadata(m)
 def test_unsupported_metric_rejected(self):
  m=dict(META,metric="vague_score")
  with self.assertRaises(ValueError): validate_metadata(m)
 def test_metric_unit_mismatch_rejected(self):
  m=dict(META,unit="TVD")
  with self.assertRaises(ValueError): validate_metadata(m)
 def test_probability_bounds(self):
  with self.assertRaises(ValueError): normalize_rows([{"logical_error":"1.2"}],META,"x.csv","a"*64)
 def test_non_numeric_rejected(self):
  with self.assertRaises(ValueError): normalize_rows([{"logical_error":"unknown"}],META,"x.csv","a"*64)
 def test_provenance_digest_attached(self):
  out=normalize_rows([{"logical_error":"0.02"}],META,"x.csv","a"*64)
  self.assertEqual(out[0]["source_sha256"],"a"*64)
 def test_import_never_promotes_to_verified(self):
  out=normalize_rows([{"logical_error":"0.02"}],META,"x.csv","a"*64)
  self.assertEqual(out[0]["evidence_status"],"IMPORTED_UNVERIFIED")
 def test_comparison_protocol_gate(self):
  a={"task":"memory","qec_mode":"memory","postselection":"none","metric":"logical_error_per_cycle","unit":"probability/cycle","protocol_id":"p","noise_model":"n","decoder":"d"}
  self.assertFalse(compare_records(a,dict(a,decoder="other"))["comparable"])
 def test_comparison_same_protocol(self):
  a={"task":"memory","qec_mode":"memory","postselection":"none","metric":"logical_error_per_cycle","unit":"probability/cycle","protocol_id":"p","noise_model":"n","decoder":"d"}
  self.assertTrue(compare_records(a,dict(a))["comparable"])
 def test_grouped_report_does_not_pool_metrics(self):
  base={"metric":"m","unit":"u","task":"t","protocol_id":"p","value":.1,"evidence_status":"IMPORTED_UNVERIFIED"}
  r=report([base,dict(base,metric="other")])
  self.assertEqual(len(r),2)
 def test_sha256_stable(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x"; p.write_text("abc")
   self.assertEqual(sha256_file(p),hashlib.sha256(b"abc").hexdigest())
if __name__=="__main__": unittest.main()
