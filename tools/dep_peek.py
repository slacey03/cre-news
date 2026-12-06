import sys, json
sys.path.insert(0, "tools")
from db import connect
c = connect()
r = c.execute("select name, address, parcel, applicant, use, request, timeline from pipeline where id='bc0099f6e85427ca'").fetchone()
print("SHEETZ", r[:6])
for t in (r[6] if isinstance(r[6], list) else json.loads(r[6]) if r[6] else []):
    print("  T", t.get("date"), t.get("kind"), t.get("board"), str(t.get("document_id"))[:40], (t.get("request") or "")[:160], t.get("url", "")[:120])
cols = [x[0] for x in c.execute("select column_name from information_schema.columns where table_name='news_mentions'").fetchall()]
print("NMCOLS", cols)
for row in c.execute("select * from news_mentions where project_id in ('bc0099f6e85427ca','1ff175934e4a2f1f') or article_id in ('69c850d32493','91226e8e6dc2','cf85dfe5f305','ec3e1f4a08b4') limit 20").fetchall():
    print("NM", [str(x)[:200] for x in row])
for aid in ['69c850d32493','91226e8e6dc2','cf85dfe5f305','ec3e1f4a08b4']:
    print("ART", c.execute("select id, title, published, link from news_articles where id=%s", (aid,)).fetchone())
