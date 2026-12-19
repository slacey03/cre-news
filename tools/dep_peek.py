"""Probe (read-only): functional-gov-wp document pages."""
import re, json, requests
UA = "ZoningTrack (zoningtrack.com)"
for base, u in [("https://www.fountainhill.org", "https://www.fountainhill.org/document/planning-commision-agenda-september-14th-2026/"),
                ("https://penargylborough.com", "https://penargylborough.com/document/council-agenda-december-14th-2026/")]:
    print("ROBOTS", requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=30).text[:600].replace("\n", " | "))
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40); t = r.text
    print("PAGE", u, r.status_code, len(t))
    urls = list(dict.fromkeys(re.findall(r'(?:href|src|data-[a-z-]+)=["\']([^"\']+)', t)))
    for x in urls:
        if not re.search(r'\.(css|js|png|jpg|jpeg|ico|svg|woff2?)(\?|$)|fonts\.|/wp-includes/', x): print("  U", x[:200])
    for m in re.finditer(r'wp-json/wp/v2/[a-z_-]+/\d+', t): print("  API", m.group(0))
    body = re.sub(r'<(script|style|svg)[^>]*>.*?</\1>', '', t, flags=re.S | re.I)
    body = re.sub(r'<[^>]+>', ' ', body); body = re.sub(r'\s+', ' ', body)
    i = body.find('Agenda'); print("  TEXT", body[max(0, i-300):i+1200])
    api = re.search(r'(https?://[^"\']+/wp-json/wp/v2/[a-z_-]+/\d+)', t)
    if api:
        j = requests.get(api.group(1), headers={"User-Agent": UA}, timeout=30)
        print("  JSON", j.status_code, re.sub(r'\s+', ' ', j.text)[:2000])
