"""Safe, checksum-gated acquisition for a pinned Zenodo QEC dataset."""
from __future__ import annotations
import hashlib, json, os, urllib.request, zipfile
from pathlib import Path, PurePosixPath

def sha256_file(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
 return h.hexdigest()

def md5_file(path):
 h=hashlib.md5()
 with open(path,"rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
 return h.hexdigest()

def verify_archive(path, target):
 p=Path(path)
 if not p.is_file(): raise FileNotFoundError(path)
 md5=md5_file(p)
 if md5.lower()!=target["md5"].lower():
  raise ValueError(f"MD5 mismatch: expected {target['md5']}, got {md5}")
 with zipfile.ZipFile(p) as z:
  bad=z.testzip()
  if bad: raise ValueError(f"corrupt ZIP member: {bad}")
  members=z.infolist()
  for m in members:
   name=PurePosixPath(m.filename)
   if name.is_absolute() or ".." in name.parts:
    raise ValueError(f"unsafe archive path: {m.filename}")
 return {"filename":p.name,"bytes":p.stat().st_size,"md5":md5,
         "sha256":sha256_file(p),"zip_members":len(members),
         "zip_integrity":"PASS","path_safety":"PASS"}

def download(target, destination, timeout=60):
 destination=Path(destination)
 destination.parent.mkdir(parents=True,exist_ok=True)
 request=urllib.request.Request(target["download_url"],headers={"User-Agent":"MARX-MCOIN-QCORE/3.6 research acquisition"})
 tmp=destination.with_suffix(destination.suffix+".part")
 try:
  with urllib.request.urlopen(request,timeout=timeout) as response, tmp.open("wb") as out:
   while True:
    chunk=response.read(1024*1024)
    if not chunk: break
    out.write(chunk)
  result=verify_archive(tmp,target)
  tmp.replace(destination)
  result["download_status"]="DOWNLOADED_AND_VERIFIED"
  return result
 except Exception:
  if tmp.exists(): tmp.unlink()
  raise

def safe_extract(archive, target_dir, target):
 verified=verify_archive(archive,target)
 target_dir=Path(target_dir)
 target_dir.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(archive) as z:
  for m in z.infolist():
   name=PurePosixPath(m.filename)
   if name.is_absolute() or ".." in name.parts: raise ValueError("unsafe archive path")
  z.extractall(target_dir)
 readmes=[p for p in target_dir.rglob("*") if p.is_file() and p.name.lower().startswith("readme")]
 return {"archive_verification":verified,"extracted_files":sum(1 for p in target_dir.rglob("*") if p.is_file()),
         "readme_candidates":[str(p.relative_to(target_dir)) for p in readmes],
         "status":"EXTRACTED_PENDING_MANUAL_SCHEMA_REVIEW"}

def main():
 import argparse
 ap=argparse.ArgumentParser()
 ap.add_argument("--target",default="acquisition/target_dataset.json")
 ap.add_argument("--destination",default="acquisition/raw/google_reinforcement_learning_qec.zip")
 ap.add_argument("--extract-to",default=None)
 args=ap.parse_args()
 target=json.loads(Path(args.target).read_text(encoding="utf-8"))
 result=download(target,args.destination)
 if args.extract_to: result["extraction"]=safe_extract(args.destination,args.extract_to,target)
 print(json.dumps(result,indent=2))
if __name__=="__main__": main()
