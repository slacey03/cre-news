"""Probe: Boardwalk's public coverage file (robots.txt checked first). Read-only; nothing saved to our database."""
import os, sys, csv, io, json, collections, urllib.robotparser, requests
sys.path.insert(0, os.path.dirname(__file__))
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com)"
rp = urllib.robotparser.RobotFileParser("https://boardwalkai.com/robots.txt"); rp.read()
url = "https://boardwalkai.com/data/coverage.csv"
print("T robots allows coverage.csv:", rp.can_fetch(UA, url), "| disallows /projects/:", not rp.can_fetch(UA, "https://boardwalkai.com/projects/x"))
if not rp.can_fetch(UA, url): sys.exit()
r = requests.get(url, headers={"User-Agent": UA}, timeout=60); print("T status", r.status_code, len(r.text), "bytes")
rows = list(csv.DictReader(io.StringIO(r.text)))
print("T columns:", list(rows[0].keys())); print("T sample:", rows[0]); print("T rows:", len(rows))
os.makedirs("out", exist_ok=True); open("out/bw_coverage.csv", "w").write(r.text)
