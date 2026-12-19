"""Probe (read-only): Cranberry agenda portal."""
import re, requests, urllib.robotparser
from urllib.parse import urljoin
UA = "ZoningTrack (zoningtrack.com)"
print("ROBOTS", requests.get("https://agenda.cranberrytownship.org/robots.txt", headers={"User-Agent": UA}, timeout=30).text[:500].replace("\n"," | "))
u = "https://agenda.cranberrytownship.org/agenda/cranberry"
r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
print("PAGE", r.status_code, r.url, len(r.text))
print("HEAD", re.sub(r'\s+', ' ', r.text)[:1500])
for m in re.finditer(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.S | re.I):
    print("  L", re.sub(r'<[^>]+>|\s+', ' ', m.group(2)).strip()[:80], "|", urljoin(r.url, m.group(1))[:170])
