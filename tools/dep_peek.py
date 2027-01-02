"""Probe: East Coventry new site structure."""
import re, requests
from bs4 import BeautifulSoup
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
for u in ["https://eastcoventry-pa.gov/agendasandminutes", "https://eastcoventry-pa.gov/planningcommission"]:
    r = requests.get(u, headers=H, timeout=30)
    s = BeautifulSoup(r.text, "html.parser")
    print("PAGE", u)
    for f in s.find_all(["iframe", "embed", "object"]): print("   IF", f.get("src") or f.get("data"))
    for sc in s.find_all("script", src=True): print("   SC", sc["src"][:120])
    for m in re.finditer(r".{0,200}\.pdf.{0,120}", r.text, re.I): print("   PDF", m.group(0)[:330])
    for m in re.finditer(r"(https?://[^\"' ]*(api|agenda|document|meeting|municode|civic|granicus|boarddocs|ecode)[^\"' ]*)", r.text, re.I): print("   URL", m.group(1)[:150])
    main = s.find("main") or s.body
    print("   TEXT", main.get_text(" ", strip=True)[:1500])
print("ROBOTS", requests.get("https://eastcoventry-pa.gov/robots.txt", headers=H, timeout=30).status_code)
