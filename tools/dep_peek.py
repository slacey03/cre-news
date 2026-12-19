"""Probe (read-only): Cranberry Twp agendas."""
import re, requests
from urllib.parse import urljoin
UA = "ZoningTrack (zoningtrack.com)"
r = requests.get("https://www.cranberrytownship.org/323/Minutes-Agendas", headers={"User-Agent": UA}, timeout=40)
print("RAW", r.status_code, r.url, re.sub(r'\s+', ' ', r.text)[:2500])
for u in ["https://www.cranberrytownship.org/814/Planning-Development", "https://www.cranberrytownship.org/sitemap"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    print("PAGE", u, r.status_code, len(r.text))
    for m in re.finditer(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.S | re.I):
        t = re.sub(r'<[^>]+>|\s+', ' ', m.group(2)).strip()
        if re.search(r'agenda|minute|planning|zoning|meeting|board|review|develop|plan', t + m.group(1), re.I):
            print("  L", t[:80], "|", urljoin(u, m.group(1))[:170])
