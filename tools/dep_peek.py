"""Probe: Upper Uwchlan land dev archive."""
import re, requests
from bs4 import BeautifulSoup
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
B = "https://www.upperuwchlan-pa.gov/"
r = requests.get(B + "robots.txt", headers=H, timeout=30); print("ROBOTS", r.status_code, r.text[:600])
for p in ["Archive.aspx?AMID=56", "Archive.aspx"]:
    r = requests.get(B + p, headers=H, timeout=30)
    s = BeautifulSoup(r.text, "html.parser")
    print("PAGE", p, r.status_code, len(r.text))
    for sel in s.find_all("select", id=re.compile(r"^amid", re.I)):
        lab = sel.find_previous("label")
        print(" SEL", sel.get("id"), lab.get_text(" ", strip=True) if lab else "", len(sel.find_all("option")))
    for a in s.find_all("a", href=re.compile(r"ArchiveCenter/ViewFile|Archive\.aspx\?(ADID|AMID)", re.I))[:80]:
        print("  A", a["href"], "|", " ".join(a.get_text(" ", strip=True).split())[:90])
    if p.endswith("56"):
        t = s.get_text("\n", strip=True); i = t.find("Subdivision"); print(t[i:i+3000])
