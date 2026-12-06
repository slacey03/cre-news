"""
Real article links for NewsTracker. Google News feeds give a news.google.com redirect for each story, and Google
sometimes blocks people who click those ("We're sorry... automated queries"). This finds each story's own address
on the publisher's site and stores it in news_articles.real_link, which NewsTracker links to instead.

1) Free: stories the AI already read have their real address in news_reads.url.
2) The rest are decoded a few hundred per run, slowly (googlenewsdecoder), newest first.
   A story that can't be decoded is retried after a week, at most 3 times.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from db import connect, run_ddl

MAX = int(os.environ.get("MAX_LINKS", "300"))

SETUP = """
alter table news_articles add column if not exists real_link text;
alter table news_articles add column if not exists link_tries int not null default 0;
alter table news_articles add column if not exists link_tried_at timestamptz;
"""


def main():
    conn = connect()
    run_ddl(conn, SETUP)
    n = conn.execute("""update news_articles a set real_link = r.url from news_reads r
                         where r.article_id = a.id and a.real_link is null and r.url like 'http%%' and r.url not like '%%news.google.com%%'""").rowcount
    conn.commit()
    print(f"{n} real links filled from stories already read")
    conn.execute("""update news_articles set real_link = data->>'link'
                     where real_link is null and data->>'link' like 'http%%' and data->>'link' not like '%%news.google.com%%'""")
    conn.commit()
    todo = conn.execute("""select id, data->>'link' from news_articles
                            where real_link is null and data->>'link' like '%%news.google.com%%' and link_tries < 3
                              and (link_tried_at is null or link_tried_at < now() - interval '7 days')
                            order by published_ts desc nulls last limit %s""", (MAX,)).fetchall()
    from googlenewsdecoder import gnewsdecoder
    ok = fail = 0
    for aid, link in todo:
        url = None
        try:
            d = gnewsdecoder(link, interval=2)
            if d.get("status") or d.get("success"):
                url = d.get("decoded_url")
        except Exception:
            pass
        if url and url.startswith("http") and "news.google.com" not in url:
            conn.execute("update news_articles set real_link = %s where id = %s", (url, aid)); ok += 1
        else:
            conn.execute("update news_articles set link_tries = link_tries + 1, link_tried_at = now() where id = %s", (aid,)); fail += 1
            if fail >= 15 and ok == 0:
                conn.commit(); print("Google is refusing lookups right now; stopping until the next run"); break
        conn.commit()
    left = conn.execute("select count(*) from news_articles where real_link is null").fetchone()[0]
    print(f"decoded {ok}, failed {fail}; {left} stories still on Google links")


if __name__ == "__main__":
    main()
