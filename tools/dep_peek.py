"""Probe: what WFMZ's search feed returns for an old headline (read only)."""
import feedparser, requests
from urllib.parse import quote_plus
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
for q in ["3 development projects slated for South Whitehall Township", "South Whitehall development projects slated"]:
    for extra in ["", "&s=start_time&sd=asc", "&d1=2018-01-01&d2=2019-12-31"]:
        url = f"https://www.wfmz.com/search/?f=rss&t=article&l=10&q={quote_plus(q)}{extra}"
        r = requests.get(url, headers=UA, timeout=30); f = feedparser.parse(r.content)
        print("Q", q[:40], extra, r.status_code, len(f.entries))
        for e in f.entries[:5]: print("   ", e.get("published"), e.get("title", "")[:80], e.get("link", "")[:110])
r = requests.get("https://www.wfmz.com/robots.txt", headers=UA, timeout=30); print(r.text[:600])
