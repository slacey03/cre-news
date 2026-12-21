"""Create/refresh the schema and upsert collected documents into Supabase Postgres.
Reads data/<key>/documents.json + text files. Idempotent: safe to run after every collection.
Only new or changed documents are written (same id + file hash + url/date/kind/title = skipped), in small committed
batches, so a run takes minutes and never holds long locks that block the site or other jobs."""
import glob, json, os, sys
import psycopg
sys.path.insert(0, os.path.dirname(__file__))
from db import connect, run_ddl
from psycopg.types.json import Jsonb

ROOT = os.path.join(os.path.dirname(__file__), "..")
COLS = {"municipality", "county", "board", "kind", "meeting_date", "url", "source_page", "sha256", "pages",
        "chars", "ocr", "rolling", "agenda_items", "collected_at"}

def clean(x):
    """Remove NUL characters (from PDF text) that Postgres can't store."""
    if isinstance(x, str): return x.replace("\x00", "")
    if isinstance(x, list): return [clean(i) for i in x]
    if isinstance(x, dict): return {k: clean(v) for k, v in x.items()}
    return x


BATCH = 200


def main():
    conn = connect()
    run_ddl(conn, open(os.path.join(ROOT, "db", "schema.sql")).read())
    have = {r[0]: tuple(r[1:]) for r in conn.execute(
        "select id, sha256, url, meeting_date::text, kind, title from documents").fetchall()}
    with conn:
        n = skipped = pending = 0
        for idx in sorted(glob.glob(os.path.join(ROOT, "data", "*", "documents.json"))):
            key = os.path.basename(os.path.dirname(idx))
            town = key.removesuffix("-plans")   # a town's plan-postings folder belongs to the town itself
            docs = json.load(open(idx))
            if not docs:
                continue
            first = next(iter(docs.values()))
            conn.execute("""insert into municipalities (key, name, county) values (%s,%s,%s)
                            on conflict (key) do update set name=excluded.name, county=excluded.county, updated_at=now()""",
                         (town, first.get("municipality"), first.get("county")))
            for doc_id, v in docs.items():
                v = clean(v)
                title0 = v.get("title") or (v.get("text") if isinstance(v.get("text"), str) else None)
                if have.get(f"{key}/{doc_id}") == (v.get("sha256"), v.get("url"), v.get("meeting_date") or None, v.get("kind"), title0):
                    skipped += 1
                    continue
                tp = os.path.join(os.path.dirname(idx), "text", doc_id + ".txt")
                body = open(tp, errors="replace").read().replace("\x00", "") if os.path.exists(tp) else None
                title = v.get("title") or (v.get("text") if isinstance(v.get("text"), str) else None)
                meta = {k: x for k, x in v.items() if k not in COLS and k not in ("title", "text")}
                conn.execute("""
                    insert into documents (id, municipality_key, municipality, county, board, kind, meeting_date, title, url,
                        source_page, sha256, pages, chars, ocr, rolling, agenda_items, meta, body, collected_at)
                    values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    on conflict (id) do update set board=excluded.board, kind=excluded.kind, meeting_date=excluded.meeting_date,
                        title=excluded.title, url=excluded.url, source_page=excluded.source_page, sha256=excluded.sha256,
                        pages=excluded.pages, chars=excluded.chars, ocr=excluded.ocr, rolling=excluded.rolling,
                        agenda_items=excluded.agenda_items, meta=excluded.meta, body=excluded.body,
                        collected_at=excluded.collected_at, loaded_at=now(),
                        extracted_at = case when documents.sha256 is distinct from excluded.sha256 then null else documents.extracted_at end
                    """,
                    (f"{key}/{doc_id}", town, v.get("municipality"), v.get("county"), v.get("board"), v.get("kind"),
                     v.get("meeting_date") or None, title, v.get("url"), v.get("source_page"), v.get("sha256"),
                     v.get("pages"), v.get("chars"), v.get("ocr"), v.get("rolling"),
                     Jsonb(v["agenda_items"]) if v.get("agenda_items") is not None else None, Jsonb(meta), body,
                     v.get("collected_at")))
                n += 1; pending += 1
                if pending >= BATCH:
                    conn.commit(); pending = 0
                    print(f"  {n} written so far", flush=True)
        conn.commit()
        tot = conn.execute("select count(*), count(distinct municipality_key) from documents").fetchone()
        print(f"Wrote {n} new or changed documents ({skipped} unchanged, skipped). Supabase now holds {tot[0]} documents from {tot[1]} municipalities.")

if __name__ == "__main__":
    main()
# run: 2026-11-07T12:14
