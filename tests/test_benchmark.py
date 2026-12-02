import unittest
from qcore.benchmark import validate_record, qualification, comparability, wilson_interval
import json
from pathlib import Path

class EvidenceIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records=json.loads((Path(__file__).parents[1]/"data/benchmark_records.json").read_text())
    def test_all_records_schema_valid(self):
        for r in self.records: self.assertTrue(validate_record(r))
    def test_legacy_mismatch_quarantined(self):
        self.assertFalse(qualification(self.records[0])["eligible"])
    def test_qualitative_not_leaderboard(self):
        self.assertEqual(qualification(self.records[1])["reason"].split(":")[0],"QUALITATIVE_ONLY")
    def test_fake_raw_counts_rejected(self):
        r=dict(self.records[2]); r["successes"]=79500; r["trials"]=100000
        with self.assertRaises(ValueError): validate_record(r)
    def test_verified_needs_raw_data(self):
        r=dict(self.records[0]); r.update(status="VERIFIED",primary_source_verified=True,
            raw_observations_available=False,source_url="https://example.org",protocol_id="p")
        with self.assertRaises(ValueError): validate_record(r)
    def test_metric_mismatch_blocks_pooling(self):
        a={"logical_task":"memory","qec_mode":"memory","postselection":"no","metric":"logical_error","unit":"p/cycle","protocol_id":"a"}
        b=dict(a,metric="TVD")
        self.assertFalse(comparability(a,b)["comparable"])
    def test_protocol_mismatch_blocks_pooling(self):
        a={"logical_task":"memory","qec_mode":"memory","postselection":"no","metric":"logical_error","unit":"p/cycle","protocol_id":"a"}
        self.assertFalse(comparability(a,dict(a,protocol_id="b"))["comparable"])
    def test_wilson_interval(self):
        lo,hi=wilson_interval(50,100)
        self.assertLess(lo,.5); self.assertGreater(hi,.5)
    def test_invalid_counts_rejected(self):
        with self.assertRaises(ValueError): wilson_interval(101,100)
    def test_all_records_fail_closed(self):
        self.assertTrue(all(not qualification(r)["eligible"] for r in self.records))
if __name__=="__main__": unittest.main()
