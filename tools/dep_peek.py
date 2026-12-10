import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
for r in c.execute("""select pid, state, wait_event_type, wait_event, now()-xact_start as xact, now()-query_start as q, left(regexp_replace(query, '\s+', ' ', 'g'), 160)
   from pg_stat_activity where datname=current_database() and pid<>pg_backend_pid() and state<>'idle' order by xact desc nulls last""").fetchall(): print("ACT", r)
for r in c.execute("""select blocked.pid, blocking.pid, left(blocking.query,100), now()-blocking.xact_start from pg_stat_activity blocked
   join pg_stat_activity blocking on blocking.pid = any(pg_blocking_pids(blocked.pid))""").fetchall(): print("BLOCK", r)
print("DOCS", c.execute("select count(*), max(loaded_at) from documents").fetchone())
print("SIZE", c.execute("select pg_size_pretty(pg_database_size(current_database())), pg_size_pretty(pg_total_relation_size('documents'))").fetchone())
