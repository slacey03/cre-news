"""Probe: explore city meeting pages (robots.txt checked with the collector's identity). Read-only."""
import re, sys, time, urllib.robotparser, requests
from urllib.parse import urljoin, urlparse
sys.path.insert(0, "collectors")
from civicplus import UA
print("T UA:", UA)
URLS = ["https://scrantonpa.gov/your-government/bca/city-planning-commission/", "https://scrantonpa.gov/your-government/bca/zoning-board/",
        "https://scrantonpa.gov/your-government/bca/historical-architecture-review-board/", "https://scrantonpa.gov/your-government/oecd/planning/land-development-and-subdivision/",
        "https://www.erie.pa.us/government/authorities,_boards_and_commissions/index.php",
        "https://www.yorkcity.org/decd/bureau-of-planning-and-zoning/", "https://www.catasauqua.org/165/Agendas-Minutes"]
rps = {}
def allowed(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    if h not in rps:
        rp = urllib.robotparser.RobotFileParser()
        try:
            rr = requests.get(h + "/robots.txt", headers={"User-Agent": UA}, timeout=30)
            print(f"T   robots {h}: {rr.status_code}", " | ".join(l for l in rr.text.splitlines() if l.lower().startswith(("user-agent", "disallow")))[:300] if rr.status_code == 200 else "")
            rp.parse(rr.text.splitlines() if rr.status_code == 200 else [])
        except Exception as e:
            print("T   robots error", e); rp.parse(["User-agent: *", "Disallow: /"])
        rps[h] = rp
    return rps[h].can_fetch(UA, u)
for u in URLS:
    ok = allowed(u); print(f"T == {u} robots-allowed={ok}")
    if not ok: continue
    try: r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    except Exception as e: print("T   error", e); continue
    print("T   status", r.status_code, len(r.text), "| pdf links:", len(re.findall(r"\\.pdf", r.text, re.I)))
    links = re.findall(r'href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.S | re.I)
    seen = 0
    for href, txt in links:
        t = re.sub(r"<[^>]+>|\s+", " ", txt).strip()
        full = urljoin(u, href)
        if re.search(r"zoning|planning|agenda|minutes|hearing|diligent|\.pdf|meeting|docs\.google|drive|AgendaCenter|Archive", full + " " + t, re.I) and not re.search(r"translate|#|wp-admin|xmlrpc", full):
            print(f"T   {t[:60]!r:64s} {full[:150]}"); seen += 1
            if seen >= 30: break
    time.sleep(1)
