"""Probe (read-only): for each na studios town, which hidden document folders exist, and does a calendar list PC dates."""
import os, re, sys, time, requests
from urllib.parse import urljoin
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from nastudios import SITES
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
s = requests.Session(); s.headers["User-Agent"] = UA
FOLDERS = ["planning", "plan", "pc", "zoning", "zhb", "zoninghearing", "agendas", "agenda", "minutes"]
for key, name, county, home in SITES:
    base = home if home.endswith("/") else home + "/"
    out = []
    for f in FOLDERS:
        try:
            r = s.get(base + f + "/", timeout=15, allow_redirects=False)
            out.append(f"{f}:{r.status_code}")
        except Exception as e:
            out.append(f"{f}:ERR")
        time.sleep(0.3)
    cal = ""
    try:
        h = s.get(base, timeout=15).text
        links = re.findall(r'href="([^"]*(?:calendar|meeting|schedule)[^"]*)"', h, re.I)[:3]
        for l in links:
            t = s.get(urljoin(base, l), timeout=15).text
            pc = len(re.findall(r"planning", t, re.I)); dates = len(re.findall(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}", t))
            cal += f" {l}(planning x{pc}, dates x{dates})"
    except Exception:
        pass
    print("T", key, "|", " ".join(out), "|", cal[:200])
