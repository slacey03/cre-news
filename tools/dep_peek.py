"""Probe: Chester County plan review reports + maps."""
import re, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
for u in ["https://www.chescoplanning.org/PlanReview/Reports.cfm", "https://www.chescoplanning.org/PlanReview/Maps.cfm"]:
    r = requests.get(u, headers=H, timeout=30)
    print("GET", u, r.status_code, len(r.text))
    s = BeautifulSoup(r.text, "html.parser")
    body = s.get_text(" ", strip=True)
    i = body.find("Plan Review")
    print("   TXT", body[body.find("Home", 2000):][:1500])
    for f in s.find_all(["iframe", "form"]): print("   F", f.name, f.get("src") or f.get("action"), [i.get("name") for i in f.find_all(["input", "select"])][:10])
    for a in s.find_all("a", href=True):
        h = urljoin(u, a["href"])
        if re.search(r"report|\.pdf|review|arcgis|map", h, re.I) and "chescoplanning.org/PlanReview/Introduction" not in h: print("   A", a.get_text(" ", strip=True)[:60], "|", h[:140])
