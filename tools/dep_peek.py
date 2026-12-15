"""Probe (read-only): Upper Uwchlan LD archive contents."""
import sys, re, requests, fitz
sys.path.insert(0, "collectors")
from civicplus import UA
from bs4 import BeautifulSoup
H = "https://www.upperuwchlan-pa.gov"
s = requests.Session(); s.headers["User-Agent"] = UA
r = s.get(H + "/robots.txt", timeout=30); print("R", r.status_code, r.text[:600].replace("\n", " | "))
r = s.get(H + "/Archive.aspx?AMID=56", timeout=30)
soup = BeautifulSoup(r.text, "html.parser")
items = []
for a in soup.find_all("a", href=True):
    if "ADID=" in a["href"]:
        t = " ".join(a.get_text(" ", strip=True).split()); items.append((a["href"], t))
print("T n", len(items))
for h, t in items[:80]: print("T", h, "|", t[:100])
seen = 0
for h, t in items[:4]:
    u = H + "/" + h.lstrip("/")
    x = s.get(u, timeout=60)
    print("P", u, x.status_code, x.headers.get("content-type"), len(x.content))
    if x.content[:4] == b"%PDF":
        d = fitz.open(stream=x.content, filetype="pdf")
        print("P   pages", d.page_count, [ (round(p.rect.width), round(p.rect.height)) for p in d][:6], d[0].get_text()[:200].replace("\n", " "))
