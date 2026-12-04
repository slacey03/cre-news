"""Read-only: dashboard payload size per project."""
import os, psycopg
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    n, avg, tot = c.execute("select count(*), avg(pg_column_size(p.*))::int, pg_size_pretty(sum(pg_column_size(p.*))) from pipeline p").fetchone()
    print("ROWS", n, "avg bytes", avg, "total", tot)
    print("COLS", c.execute("""select string_agg(a.attname || ':' || coalesce(avg_width,0), ', ' order by avg_width desc)
        from pg_attribute a left join pg_stats s on s.tablename='pipeline' and s.attname=a.attname
        where a.attrelid='pipeline'::regclass and a.attnum>0 and not a.attisdropped""").fetchone()[0][:600])
    print("COUNTIES", c.execute("select count(distinct county) from pipeline").fetchone())
