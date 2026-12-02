import unittest, tempfile, zipfile, hashlib, json
from pathlib import Path
from qcore.acquire import md5_file, sha256_file, verify_archive, safe_extract

class AcquisitionTests(unittest.TestCase):
 def make_target(self,p):
  return {"md5":md5_file(p),"download_url":"https://example.org/data.zip"}
 def test_valid_zip_hashes(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("README.txt","dataset readme")
   r=verify_archive(p,self.make_target(p))
   self.assertEqual(r["zip_integrity"],"PASS")
   self.assertEqual(len(r["sha256"]),64)
 def test_md5_mismatch_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("a.txt","a")
   with self.assertRaises(ValueError): verify_archive(p,{"md5":"0"*32})
 def test_missing_archive_rejected(self):
  with self.assertRaises(FileNotFoundError): verify_archive("/missing/archive.zip",{"md5":"0"*32})
 def test_corrupt_zip_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"bad.zip"; p.write_bytes(b"not a zip")
   with self.assertRaises(zipfile.BadZipFile): verify_archive(p,{"md5":md5_file(p)})
 def test_parent_traversal_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"bad.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("../escape.txt","bad")
   with self.assertRaises(ValueError): verify_archive(p,self.make_target(p))
 def test_absolute_path_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"bad.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("/escape.txt","bad")
   with self.assertRaises(ValueError): verify_archive(p,self.make_target(p))
 def test_safe_extract_readme(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"ok.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("data/README.md","schema details")
   out=Path(d)/"out"
   r=safe_extract(p,out,self.make_target(p))
   self.assertEqual(r["status"],"EXTRACTED_PENDING_MANUAL_SCHEMA_REVIEW")
   self.assertIn("data/README.md",r["readme_candidates"])
 def test_sha256_deterministic(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x"; p.write_text("abc")
   self.assertEqual(sha256_file(p),hashlib.sha256(b"abc").hexdigest())
 def test_md5_deterministic(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x"; p.write_text("abc")
   self.assertEqual(md5_file(p),hashlib.md5(b"abc").hexdigest())
 def test_target_is_version_pinned(self):
  t=json.loads((Path(__file__).parents[1]/"acquisition/target_dataset.json").read_text())
  self.assertEqual(t["version"],"1.0.0")
  self.assertEqual(t["status"],"PENDING_DOWNLOAD")
if __name__=="__main__": unittest.main()
