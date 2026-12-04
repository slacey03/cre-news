import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"], autocommit=True)
print("size", c.execute("select pg_size_pretty(pg_database_size(current_database()))").fetchone())
for r in c.execute("""select pid, usename, state, now()-xact_start as xact_age, now()-query_start as q_age, wait_event_type, left(regexp_replace(query,'\\s+',' ','g'),140)
                      from pg_stat_activity where datname = current_database() and pid <> pg_backend_pid() and state <> 'idle' order by xact_start nulls last"""):
    print(r)
print("locks on pipeline:")
for r in c.execute("""select l.pid, l.mode, l.granted from pg_locks l join pg_class t on t.oid = l.relation where t.relname in ('pipeline','projects','documents')"""):
    print(r)
print("count", c.execute("select count(*) from pipeline").fetchone())
