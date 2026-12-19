"""Probe (read-only): Cranberry Twp pages."""
import re, requests
from urllib.parse import urljoin
UA = "ZoningTrack (zoningtrack.com)"
for u in ["https://www.cranberrytownship.org/610/Under-Review", "https://www.cranberrytownship.org/323/Minutes-Agendas"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    print("PAGE", u, r.status_code, len(r.text))
    i = r.text.find('id="moduleContent"'); i = i if i > 0 else r.text.find('<main')
    seg = r.text[i:]
    for m in re.finditer(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', seg, re.S | re.I):
        print("  L", re.sub(r'<[^>]+>|\s+', ' ', m.group(2)).strip()[:90], "|", urljoin(u, m.group(1))[:170])
    print("  TXT", re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)[^>]*>.*?</\1>', '', seg[:60000], flags=re.S)))[:3000])
