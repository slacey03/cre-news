"""Read-only: documents read so far, by meeting month; database size."""
import os, psycopg
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    print("DOCS", c.execute("select count(*), count(extracted_at), sum(chars) from documents").fetchone())
    print("SIZE", c.execute("select pg_size_pretty(pg_database_size(current_database())), pg_database_size(current_database())").fetchone())
    print("DOCTABLE", c.execute("select pg_size_pretty(pg_total_relation_size('documents'))").fetchone())
    for r in c.execute("select to_char(date_trunc('quarter', meeting_date),'YYYY-\"Q\"Q'), count(*) from documents where meeting_date >= '2024-01-01' group by 1 order by 1"): print("Q", r)
    print("SOURCES", c.execute("select count(distinct split_part(id,'/',1)) from documents").fetchone())
    print("RECENT6", c.execute("select count(*) from documents where meeting_date >= current_date - 190").fetchone())
