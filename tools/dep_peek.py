import sys, time
sys.path.insert(0, "tools")
from db import connect
c = connect()
for r in c.execute("""select pid, state, wait_event_type, wait_event, now()-query_start as dur, left(query, 140)
                      from pg_stat_activity where datname = current_database() and pid <> pg_backend_pid() and state <> 'idle' order by dur desc nulls last""").fetchall():
    print("ACT", r)
for r in c.execute("""select l.relation::regclass, l.mode, l.granted, a.pid, now()-a.query_start, left(a.query,80) from pg_locks l join pg_stat_activity a using (pid)
                      where l.relation is not null and l.relation::regclass::text in ('pipeline','projects','municipalities') order by l.granted""").fetchall():
    print("LOCK", r)
for label, q in [("count", "select count(*) from pipeline"),
                 ("dash", "select id, name, municipality_key, status, lat, lon, last_seen from pipeline where last_seen >= current_date - 365"),
                 ("full", "select * from pipeline where last_seen >= current_date - 365")]:
    t = time.time(); n = len(c.execute(q).fetchall()); print("TIME", label, n, round(time.time() - t, 2))
print("SIZE", c.execute("select pg_size_pretty(pg_total_relation_size('pipeline')), pg_size_pretty(sum(pg_column_size(timeline))::bigint) from pipeline").fetchone())
