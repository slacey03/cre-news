"""Probe: Upper Uwchlan land development archive (AMID=56)."""
import re, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
print("ROBOTS", requests.get("https://www.upperuwchlan-pa.gov/robots.txt", headers=H, timeout=30).text[:600])
u = "https://www.upperuwchlan-pa.gov/Archive.aspx?AMID=56"
r = requests.get(u, headers=H, timeout=30)
print("GET", r.status_code, len(r.text))
s = BeautifulSoup(r.text, "html.parser")
n = 0
for a in s.find_all("a", href=True):
    h = urljoin(u, a["href"])
    if "ADID" in h or "ViewFile" in h:
        n += 1
        row = a.find_parent(["tr", "li", "div"])
        if n <= 60: print("  A", a.get_text(" ", strip=True)[:70], "|", h[-50:], "|", (row.get_text(" ", strip=True)[:90] if row else ""))
print("N", n)
first = next((urljoin(u, a["href"]) for a in s.find_all("a", href=True) if "ADID" in a["href"]), None)
if first:
    x = requests.get(first, headers=H, timeout=60)
    print("FILE", first, x.status_code, x.headers.get("content-type"), len(x.content), x.content[:8])
    if x.content.startswith(b"%PDF"):
        import fitz
        d = fitz.open(stream=x.content, filetype="pdf")
        print("PAGES", d.page_count, [(round(p.rect.width), round(p.rect.height)) for p in d][:6])
        print("TEXT", d[0].get_text()[:400].replace("\n", " "))
