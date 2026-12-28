"""Probe (read only): Pittsburgh Development Activities Meeting pages."""
import re, requests
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
s = requests.Session(); s.headers["User-Agent"] = UA
rb = s.get("https://www.pittsburghpa.gov/robots.txt", timeout=30).text
print("ROBOTS", rb[:800].replace("\n", " ; "))
sm = s.get("https://www.pittsburghpa.gov/sitemap.xml", timeout=60).text
locs = re.findall(r"<loc>([^<]+)</loc>", sm); print("LOCS", len(locs))
for l in locs:
    if re.search(r"develop|rco|activit|PC-Agendas", l, re.I): print(" LOC", l)
