import requests, re, time
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
r = S.get("https://www.pittsburghpa.gov/robots.txt", timeout=30); print("ROBOTS", r.text[:300].replace("\n", " | "))
sm = re.findall(r"(?im)^sitemap:\s*(\S+)", r.text) or ["https://www.pittsburghpa.gov/sitemap.xml"]
for u in sm[:3]:
    time.sleep(3); x = S.get(u, timeout=60); locs = re.findall(r"<loc>([^<]+)</loc>", x.text)
    print("SITEMAP", u, x.status_code, len(locs))
    subs = [l for l in locs if l.endswith(".xml")]
    for s2 in subs[:8]:
        time.sleep(3); y = S.get(s2, timeout=60); l2 = re.findall(r"<loc>([^<]+)</loc>", y.text)
        z = [l for l in l2 if re.search(r"zoning-board|zba|planning-commission", l, re.I)]
        print("  SUB", s2, len(l2), "zba/pc", len(z), z[:5])
    z = [l for l in locs if re.search(r"zoning-board|zba|planning-commission", l, re.I)]
    print("  DIRECT zba/pc", len(z), z[:8])
