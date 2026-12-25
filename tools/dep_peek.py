"""Probe: North Franklin minutes moved (read only)."""
import re, sys, requests
sys.path.insert(0, "collectors")
from civicplus import UA
H = {"User-Agent": UA}
print("ROBOTS", requests.get("https://northfranklin.org/robots.txt", headers=H, timeout=30).text[:800])
for sm in ["https://northfranklin.org/wp-sitemap.xml", "https://northfranklin.org/sitemap_index.xml", "https://northfranklin.org/wp-sitemap-posts-page-1.xml", "https://northfranklin.org/page-sitemap.xml"]:
    r = requests.get(sm, headers=H, timeout=30)
    locs = re.findall(r"<loc>([^<]+)</loc>", r.text)
    print("SM", sm, r.status_code, len(locs))
    for u in locs:
        if re.search(r"minute|meeting|agenda|20\d\d|sitemap", u, re.I): print("   ", u)
r = requests.get("https://northfranklin.org/wp-json/wp/v2/pages?search=minutes&per_page=50&_fields=link,modified", headers=H, timeout=30)
print("API", r.status_code, r.text[:2500])
