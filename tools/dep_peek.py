import requests, re
from urllib.parse import urljoin
UA = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com/about.html)"}
def get(u):
    try:
        r = requests.get(u, headers=UA, timeout=30); return r.status_code, r.url, r.text
    except Exception as e: return str(e)[:100], u, ""
for site in ["https://www.girardtownship.com", "https://northheidelbergtwp.org", "https://bennertownship.org"]:
    s, u, t = get(site + "/robots.txt"); print("ROBOTS", site, s, t[:300].replace("\n", " | "))
    s, u, t = get(site + "/"); print("HOME", site, s, u, len(t))
    links = sorted(set(urljoin(u, h) for h in re.findall(r'href="([^"#]+)"', t)))
    for l in links:
        if re.search(r"agenda|minute|planning|meeting|supervisor|zoning|commission|document", l, re.I): print("  L", l)
for u in ["https://bennertownship.org/planning-zoning/planning-commission/", "https://www.girardtownship.com/agendas/"]:
    s, u2, t = get(u); print("PAGE", u, s, u2, len(t))
    for l in sorted(set(re.findall(r'href="([^"#]+\.pdf[^"]*)"', t, re.I)))[:15]: print("  P", l)
