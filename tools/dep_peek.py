"""Probe: back-test the new NewsTracker filter on the last 90 days (read-only; nothing changed)."""
import subprocess, sys as _s; subprocess.run([_s.executable, "-m", "pip", "install", "-q", "feedparser", "python-dateutil"], check=False)
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(__file__))
import scraper as S
from db import connect
rows = connect().execute("select id, data->>'title', coalesce(data->>'summary',''), data->>'source' from news_articles where published_ts > extract(epoch from now() - interval '90 days')").fetchall()
drop = [(t, src) for i, t, sm, src in rows if not (lambda g: g[0] and g[1] >= 3)(S.article_score(t or "", sm or ""))]
print(f"T stories 90d: {len(rows)} | would drop: {len(drop)} ({len(drop)/max(1,len(rows)):.0%})")
random.seed(3)
for t, src in random.sample(drop, min(60, len(drop))): print("T DROP:", (src or "")[:22], "|", (t or "")[:120])
