import os, shutil, subprocess, tempfile, zipfile
from pathlib import Path
from urllib.parse import urlparse
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, HttpUrl
app=FastAPI(title="FB Downloader API")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])
class Link(BaseModel): url: HttpUrl
def checked(raw):
 p=urlparse(raw)
 if p.scheme!="https" or (p.hostname or "").lower() not in {"facebook.com","www.facebook.com","m.facebook.com","mbasic.facebook.com","fb.watch"}: raise HTTPException(400,"رابط فيسبوك غير صالح.")
 return raw
def run(args,timeout=150):
 exe=shutil.which("gallery-dl")
 if not exe: raise HTTPException(503,"أداة استخراج الصور غير مثبتة.")
 try:r=subprocess.run([exe,*args],capture_output=True,text=True,timeout=timeout)
 except subprocess.TimeoutExpired: raise HTTPException(504,"انتهت مهلة استخراج المنشور.")
 if r.returncode: raise HTTPException(422,(r.stderr or r.stdout or "تعذر الوصول للمنشور.")[-700:])
 return r.stdout
@app.get("/")
def root(): return {"status":"ok","service":"FB Downloader API"}
@app.post("/api/extract")
def extract(x:Link):
 out=run(["--get-urls",checked(str(x.url))]);images=[]
 for line in out.splitlines():
  u=line.strip();p=urlparse(u)
  if p.scheme=="https" and p.hostname and (p.hostname.endswith("fbcdn.net") or p.hostname.endswith("facebook.com")) and u not in images: images.append(u)
 if not images: raise HTTPException(404,"لم يتم العثور على صور؛ قد يكون المنشور خاصًا أو غير متاح.")
 return {"images":images[:80]}
@app.post("/api/download")
def download(x:Link):
 url=checked(str(x.url));folder=tempfile.mkdtemp(prefix="fbdl-")
 try:
  run(["--directory",folder,"--no-mtime",url],180);items=[p for p in Path(folder).rglob("*") if p.is_file()]
  if not items: raise HTTPException(404,"لم يتم تنزيل صور.")
  archive=Path(folder)/"photos.zip"
  with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
   for p in items:
    if p!=archive:z.write(p,p.relative_to(folder))
  return FileResponse(archive,filename="facebook-photos.zip",media_type="application/zip")
 except Exception:
  shutil.rmtree(folder,ignore_errors=True);raise
