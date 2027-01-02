"""Probe: East Coventry Munibit resources."""
import re, requests
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
print("ROBOTS", requests.get("https://app.membershipware.com/robots.txt", headers=H, timeout=30).text[:500])
r = requests.get("https://eastcoventry-pa.gov/agendasandminutes", headers=H, timeout=30)
urls = list(dict.fromkeys(re.findall(r'"(https://app\.membershipware\.com/api/public/mwjsResources\?[^"]+)"', r.text)))
names = re.findall(r'([A-Z][A-Za-z &]+?) <mwjsresources-obj>', re.sub(r"<[^m][^>]*>", " ", r.text))
print("N", len(urls))
x = requests.get(urls[0], headers=H, timeout=30)
print("CT", x.status_code, x.headers.get("content-type"), len(x.text))
print(x.text[:2500])
for m in re.finditer(r"(fetch\(|https?://)[^\"'`\s]{0,160}", x.text): print("F", m.group(0)[:170])
