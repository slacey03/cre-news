"""Probe (read-only): plans-under-review pages."""
import re, sys, urllib.robotparser, requests
from urllib.parse import urljoin, urlparse
UA = "ZoningTrack (zoningtrack.com)"
for u in ["https://www.cranberrytownship.org/610", "https://umtownship.org/?p=401388", "https://www.uppergwynedd.org/node/18721",
          "https://www.cranberrytownship.org/AgendaCenter", "https://www.umtownship.org/meetings/"]:
    host = urlparse(u).scheme + "://" + urlparse(u).netloc
    rp = urllib.robotparser.RobotFileParser(host + "/robots.txt")
    try: rp.read(); ok = rp.can_fetch(UA, u)
    except Exception as e: ok = f"robots err {e}"
    try:
        r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    except Exception as e:
        print("PAGE", u, "ERR", e); continue
    print("PAGE", u, r.status_code, len(r.text), "robots ok:", ok, "final", r.url)
    for m in re.finditer(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.S | re.I):
        href, txt = m.group(1), re.sub(r'<[^>]+>|\s+', ' ', m.group(2)).strip()
        if re.search(r'(\.pdf|DocumentCenter/View|/files/|uploads/|Agenda|download|drive\.google|dropbox|sharefile)', href, re.I):
            print("  L", txt[:90], "|", urljoin(r.url, href)[:170])
