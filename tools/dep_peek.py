"""Probe (read-only): North Coventry download page, State College agendas page."""
import re, sys, requests
sys.path.insert(0, "collectors")
import pagewatch as P
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = requests.Session(); s.headers["User-Agent"] = UA
for u in ["https://northcoventrytownship.com/download/bos-2026-11-09/", "https://northcoventrytownship.com/download/pc-2026-04/"]:
    r = s.get(u, timeout=60, allow_redirects=True)
    print("N", u, r.status_code, r.url, r.headers.get("content-type"), len(r.content))
    for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
        h = urljoin(u, a["href"])
        if re.search(r"wpdm|download|\.pdf|uploads", h, re.I): print("NA", " ".join(a.get_text(" ", strip=True).split())[:50], "|", h[:200])
    for m in list(set(re.findall(r'[^\s"\'<>]*(?:\.pdf|wpdmdl=\d+)[^\s"\'<>]*', r.text)))[:10]: print("NM", m[:200])
    for m in re.findall(r'<a[^>]*>\s*Download\s*</a>', r.text)[:3]: print("NX", m[:400])
for u in ["https://www.statecollegepa.us/535/Agendas-Minutes"]:
    r = s.get(u, timeout=60)
    print("SC", r.status_code, len(r.text))
    for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
        t = " ".join(a.get_text(" ", strip=True).split())
        if re.search(r"civicclerk|agenda|minute|planning|council|zoning|granicus|boarddocs|portal", t + a["href"], re.I): print("SCA", t[:60], "|", urljoin(u, a["href"])[:160])
