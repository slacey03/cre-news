"""Probe: test the new plan pages (Upper Providence, Abington)."""
import sys, os, subprocess, json
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract", shell=True)
r = subprocess.run("LOOKBACK_DAYS=190 timeout 2700 python -u collectors/pagewatch.py upper-providence-montgomery-plans abington-montgomery-plans", shell=True, capture_output=True, text=True)
print("RUN"); print(r.stdout[-9000:]); print(r.stderr[-1500:])
for k in ["upper-providence-montgomery-plans", "abington-montgomery-plans"]:
    p = f"data/{k}/documents.json"
    if os.path.exists(p):
        d = json.load(open(p)); print("DOCS", k, len(d))
        for v in list(d.values())[:60]: print("  D", v["meeting_date"], v.get("pages"), v["title"][:110])
