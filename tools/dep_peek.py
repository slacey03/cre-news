"""Probe (read only): Upper Uwchlan AMID=56 listing; North Franklin sitemap."""
import re, requests
from bs4 import BeautifulSoup
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
s = requests.Session(); s.headers["User-Agent"] = UA
r = s.get("https://www.upperuwchlan-pa.gov/Archive.aspx?AMID=56", timeout=30)
soup = BeautifulSoup(r.text, "html.parser")
main = soup.find(id=re.compile("modulecontent|archive", re.I)) or soup
n = 0
for el in soup.find_all(["h2", "h3", "h4", "a", "span"]):
    if el.name == "a" and "ADID=" in el.get("href", ""):
        n += 1; print(" A", el["href"], "|", el.get_text(" ", strip=True)[:120])
    elif el.name in ("h2", "h3", "h4"): print(" H", el.name, el.get_text(" ", strip=True)[:100])
print("TOTAL", n)
r2 = s.get("https://www.upperuwchlan-pa.gov/Archive.aspx?ADID=2073", timeout=30, allow_redirects=False)
print("ADID", r2.status_code, r2.headers.get("location"), r2.headers.get("content-type"))
for u in ["https://northfranklin.org/wp-sitemap.xml", "https://northfranklin.org/sitemap.xml", "https://northfranklin.org/sitemap_index.xml", "https://northfranklin.org/page-sitemap.xml", "https://northfranklin.org/wp-sitemap-posts-page-1.xml"]:
    try:
        x = s.get(u, timeout=30); print("SM", u, x.status_code)
        for loc in re.findall(r"<loc>([^<]+)</loc>", x.text):
            if re.search(r"minute|agenda|meeting|planning|zoning|sitemap", loc, re.I): print("  LOC", loc)
    except Exception as e: print("SM", u, e)
x = s.get("https://northfranklin.org/", timeout=30)
for a in BeautifulSoup(x.text, "html.parser").find_all("a", href=True):
    print(" NFA", a["href"], "|", a.get_text(" ", strip=True)[:50])
