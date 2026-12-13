"""Probe: explore city meeting pages (robots.txt checked with the collector's identity). Read-only."""
import re, sys, time, urllib.robotparser, requests
from urllib.parse import urljoin, urlparse
sys.path.insert(0, "collectors")
from civicplus import UA
print("T UA:", UA)
URLS = ["https://scrantonpa.granicus.com/ViewPublisher.php?view_id=2", "https://scrantonpa.gov/your-government/oecd/planning/",
        "https://www.erie.pa.us/departments/economic_development/planning_and_neighborhood_resources/index.php",
        "https://www.erie.pa.us/government/city_council/agendas_minutes.php",
        "https://www.yorkcity.org/government/authorities-boards-and-commissions/",
        "https://www.catasauqua.org/"]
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
    print("T   status", r.status_code, len(r.text))
    links = re.findall(r'href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.S | re.I)
    seen = 0
    for href, txt in links:
        t = re.sub(r"<[^>]+>|\s+", " ", txt).strip()
        full = urljoin(u, href)
        if re.search(r"zoning|planning|agenda|minutes|hearing|board|commission|diligent|\.pdf|meeting", full + " " + t, re.I):
            print(f"T   {t[:60]!r:64s} {full[:150]}"); seen += 1
            if seen >= 35: break
    time.sleep(1)
