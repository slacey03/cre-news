"""Probe (read-only): Cranberry Provox meeting page."""
import re, requests
from urllib.parse import urljoin
UA = "ZoningTrack (zoningtrack.com)"
for u in ["https://agenda.cranberrytownship.org/agenda/cranberry/cranberry/meeting/details/909",
          "https://agenda.cranberrytownship.org/agenda/cranberry/cranberry/meeting/list"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    print("PAGE", r.status_code, u, len(r.text))
    for m in re.finditer(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.S | re.I):
        h = m.group(1)
        if re.search(r'details|document|attachment|download|file|pdf|agendaitem|minutes|packet', h, re.I):
            print("  L", re.sub(r'<[^>]+>|\s+', ' ', m.group(2)).strip()[:100], "|", urljoin(r.url, h)[:180])
    for f in re.findall(r'<form[^>]*>', r.text)[:5]: print("  FORM", f[:200])
d = "https://agenda.cranberrytownship.org/agenda/cranberry/cranberry/meeting/details/909"
r = requests.get(d, headers={"User-Agent": UA}, timeout=40)
links = [urljoin(d, h) for h in re.findall(r'href=["\']([^"\']+)', r.text) if re.search(r'document|attachment|download|file', h, re.I)]
for l in links[:3]:
    x = requests.get(l, headers={"User-Agent": UA}, timeout=60)
    print("GET", l, x.status_code, x.headers.get("content-type"), len(x.content), x.content[:8])
