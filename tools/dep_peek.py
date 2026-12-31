"""Probe: verify new plan site configs."""
import sys, requests
from datetime import date, timedelta
sys.path.insert(0, "collectors")
import pagewatch as pw
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
cut = (date.today() - timedelta(days=730)).isoformat()
for s in pw.SITES:
    if s[0] in ("lower-allen-cumberland-plans", "silver-spring-cumberland-plans", "hampden-cumberland-plans"):
        for u, b, o in s[3]:
            r = requests.get(u, headers=H, timeout=30)
            docs = pw.find_docs(r.text, u, b, o)
            rec = [d for d in docs if d["meeting_date"] >= cut]
            print("SITE", s[0], len(docs), "within 24mo", len(rec))
            for d in rec: print("  D", d["meeting_date"], d["title"][:100])
