"""Probe: North Franklin page discovery."""
import re, requests
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
for u in ["https://northfranklin.org/", "https://northfranklin.org/wp-sitemap.xml", "https://northfranklin.org/sitemap.xml", "https://northfranklin.org/sitemap_index.xml",
          "https://northfranklin.org/wp-json/wp/v2/pages?search=minutes&per_page=50&_fields=link,title,modified",
          "https://northfranklin.org/wp-json/wp/v2/pages?search=meeting&per_page=50&_fields=link,title,modified",
          "https://www.northfranklin.org/", "https://northfranklintwp.com/", "https://www.northfranklintownship.com/"]:
    try:
        r = requests.get(u, timeout=30, headers={"User-Agent": UA})
        print("NF", u, r.status_code, r.url, len(r.text), r.headers.get("server"), r.headers.get("x-powered-by"))
        if "wp-json" in u or "sitemap" in u: print(r.text[:2500])
        else:
            print("GEN", re.findall(r'<meta name="generator"[^>]*>', r.text)[:2])
            for h in sorted(set(re.findall(r'href="([^"]+)"', r.text))):
                if re.search(r'minute|agenda|meeting|\.pdf|202[4-7]|planning', h, re.I): print("NFLINK", h)
    except Exception as e: print("NF", u, e)
