"""Probe: North Coventry collector run; State College board pages (read-only)."""
import subprocess, sys, json, os, re, requests
subprocess.run([sys.executable, "collectors/pagewatch.py", "north-coventry-chester"])
print("H", json.load(open("data/north-coventry-chester/health.json"))[-1])
sys.path.insert(0, "collectors")
import pagewatch as P
from civicplus import UA
s = requests.Session(); s.headers["User-Agent"] = UA
for u, b in [("https://www.statecollegepa.us/531/Planning-Commission-Agendas-Minutes", "Planning Commission"),
             ("https://www.statecollegepa.us/519/Zoning-Hearing-Board-Agendas-Minutes", "Zoning Hearing Board"),
             ("https://www.statecollegepa.us/606/Borough-Council-Agendas-Minutes", "Borough Council")]:
    r = s.get(u, timeout=60)
    ds = sorted(P.find_docs(r.text, u, b, {}), key=lambda d: d["meeting_date"], reverse=True)
    print("SC", u, r.status_code, len(r.text), len(ds), r.text.lower().count(".pdf"), len(re.findall(r"content\.civicplus\.com/api/assets", r.text)))
    for d in ds[:4]: print("SCD", d["meeting_date"], d["kind"], d["title"][:50], d["url"][-90:])
    if not ds:
        for m in re.findall(r'href="([^"]+)"[^>]*>([^<]{0,60})', r.text):
            if re.search(r"agenda|minute|20\d\d|assets|civicclerk|portal", m[0] + m[1], re.I): print("SCL", m[1].strip()[:50], "|", m[0][:150])
