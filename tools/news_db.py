"""NewsTracker stories live in Supabase (members-only since Dec 2026), not in the public repo or site.

  python tools/news_db.py pull   # write articles.json (working copy for scraper.py) from the database
  python tools/news_db.py push   # save articles.json back: upsert every story, drop ones the scraper dropped, store feed status
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
from psycopg.types.json import Jsonb

PATH = os.path.join(os.path.dirname(__file__), "..", "articles.json")


def pull(conn):
    rows = conn.execute("select data from news_articles").fetchall()
    meta = dict(conn.execute("select key, value from news_meta").fetchall())
    if not rows and os.path.exists(PATH):
        print("database empty; keeping the existing articles.json for the first push"); return
    json.dump({"generated_at": (meta.get("generated_at") or ""), "feed_status": meta.get("feed_status") or {},
               "articles": [r[0] for r in rows]}, open(PATH, "w"))
    print(f"pulled {len(rows)} stories")


def push(conn):
    d = json.load(open(PATH))
    arts = d.get("articles", [])
    with conn.cursor() as c:
        c.execute("create temp table keep (id text primary key) on commit drop")
        c.executemany("insert into keep values (%s) on conflict do nothing", [(a["id"],) for a in arts])
        c.executemany("""insert into news_articles (id, published_ts, data, updated_at) values (%s, %s, %s, now())
                         on conflict (id) do update set published_ts = excluded.published_ts, data = excluded.data, updated_at = now()
                         where news_articles.data is distinct from excluded.data""",
                      [(a["id"], a.get("published_ts"), Jsonb(a)) for a in arts])
        c.execute("delete from news_articles n where not exists (select 1 from keep k where k.id = n.id)")
        for k in ("generated_at", "feed_status", "article_count", "elapsed_seconds"):
            c.execute("insert into news_meta (key, value, updated_at) values (%s, %s, now()) on conflict (key) do update set value = excluded.value, updated_at = now()",
                      (k, Jsonb(d.get(k))))
    conn.commit()
    print(f"pushed {len(arts)} stories")


if __name__ == "__main__":
    conn = connect()
    conn.execute("set statement_timeout = '5min'")
    {"pull": pull, "push": push}[sys.argv[1]](conn)
