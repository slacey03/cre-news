"""Probe: test archive towns + plan detection."""
import sys, os, subprocess, json, glob, requests
sys.path.insert(0, os.path.dirname(__file__)); sys.argv=[sys.argv[0]]
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract",shell=True)
r=subprocess.run("LOOKBACK_DAYS=75 timeout 1500 python collectors/pagewatch.py manheim-lancaster swarthmore-delaware west-brandywine-chester",shell=True,capture_output=True,text=True); print(r.stdout[-7000:]); print(r.stderr[-300:])
import plan_sheets as P
d=json.load(open("data/west-brandywine-chester/documents.json"))
for k,v in d.items():
    try:
        b=requests.get(v["url"],timeout=90,headers={"User-Agent":P.UA}).content; n,f,o=P.sheets_of(b); print("PLAN",v["title"][:60],n,"pages",f,"sheets",len(b)//1000,"KB")
    except Exception as e: print("PLAN",v["title"],"ERR",str(e)[:100])
