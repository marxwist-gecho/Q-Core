"""Large-file Zenodo acquisition with disk preflight and integrity gates."""
import hashlib, json, os, shutil, urllib.request, zipfile
from pathlib import Path, PurePosixPath

def hashes(path):
 md5=hashlib.md5(); sha=hashlib.sha256()
 with open(path,"rb") as f:
  for b in iter(lambda:f.read(4*1024*1024),b""):
   md5.update(b); sha.update(b)
 return md5.hexdigest(),sha.hexdigest()

def disk_preflight(destination, expected_bytes, reserve_bytes=2_000_000_000):
 parent=Path(destination).parent
 parent.mkdir(parents=True,exist_ok=True)
 free=shutil.disk_usage(parent).free
 required=expected_bytes+reserve_bytes
 return {"free_bytes":free,"expected_archive_bytes":expected_bytes,
         "reserve_bytes":reserve_bytes,"required_bytes":required,
         "sufficient":free>=required}

def verify(path, target):
 p=Path(path)
 if not p.is_file(): raise FileNotFoundError(path)
 md5,sha=hashes(p)
 if md5.lower()!=target["md5"].lower(): raise ValueError("publisher MD5 mismatch")
 if p.stat().st_size != target["reported_size_bytes"]: raise ValueError("archive size mismatch")
 with zipfile.ZipFile(p) as z:
  bad=z.testzip()
  if bad: raise ValueError("corrupt ZIP member: "+bad)
  for m in z.infolist():
   q=PurePosixPath(m.filename)
   if q.is_absolute() or ".." in q.parts: raise ValueError("unsafe archive member: "+m.filename)
 return {"bytes":p.stat().st_size,"md5":md5,"sha256":sha,"zip_integrity":"PASS","path_safety":"PASS"}

def download(target, destination, timeout=120, reserve_bytes=2_000_000_000):
 destination=Path(destination)
 pre=disk_preflight(destination,target["reported_size_bytes"],reserve_bytes)
 if not pre["sufficient"]: raise OSError("insufficient free disk space; preflight: "+json.dumps(pre))
 req=urllib.request.Request(target["download_url"],headers={"User-Agent":"MARX-MCOIN-QCORE/3.8"})
 part=destination.with_suffix(destination.suffix+".part")
 # Restart partial files rather than risk unsafe resume against a changed remote object.
 if part.exists(): part.unlink()
 try:
  with urllib.request.urlopen(req,timeout=timeout) as response, part.open("wb") as out:
   while True:
    chunk=response.read(4*1024*1024)
    if not chunk: break
    out.write(chunk)
  result=verify(part,target)
  part.replace(destination)
  result["download_status"]="DOWNLOADED_AND_VERIFIED"
  return result
 except Exception:
  if part.exists(): part.unlink()
  raise

def safe_extract(archive, target_dir, target):
 verification=verify(archive,target)
 target_dir=Path(target_dir); target_dir.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(archive) as z:
  for m in z.infolist():
   q=PurePosixPath(m.filename)
   if q.is_absolute() or ".." in q.parts: raise ValueError("unsafe path")
  z.extractall(target_dir)
 return {"verification":verification,"files":sum(1 for p in target_dir.rglob("*") if p.is_file()),
         "status":"EXTRACTED_SCHEMA_REVIEW_REQUIRED"}

def main():
 import argparse
 ap=argparse.ArgumentParser()
 ap.add_argument("--target",default="acquisition/target_v2.json")
 ap.add_argument("--destination",default="acquisition/raw/google_reinforcement_learning_qec_v2.zip")
 ap.add_argument("--extract-to",default=None)
 args=ap.parse_args()
 t=json.loads(Path(args.target).read_text())
 url=f'https://zenodo.org/records/18896801/files/{t["file"]}?download=1'
 t["download_url"]=url
 result=download(t,args.destination)
 if args.extract_to: result["extraction"]=safe_extract(args.destination,args.extract_to,t)
 print(json.dumps(result,indent=2))
if __name__=="__main__": main()
