"""Probe (read-only): verify the three 'saw it first' examples."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for nm in ("Bethlehem Earth Commerce Data Center", "Harvey's Corner convenience store with fueling", "Saxton Walks Planned Commercial Development"):
    r = c.execute("select id, name, municipality, first_seen, news_first, timeline, news from pipeline where name = %s", (nm,)).fetchone()
    if not r: print("T missing", nm); continue
    print("T ==", r[1], "|", r[2], "| first", r[3], "| news", r[4])
    for t in (r[5] or [])[:3]:
        print("T   rec", t.get("date"), "|", t.get("board"), "|", (t.get("request") or "")[:170].replace("\n"," "), "|", (t.get("url") or "")[:90])
    for n in sorted((r[6] or []), key=lambda n: str(n.get("date") or n.get("published") or ""))[:2]:
        print("T   news", json.dumps({k: (str(v)[:120]) for k, v in n.items() if k in ("date","published","title","source","link","url")}))
