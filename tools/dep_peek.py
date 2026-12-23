"""Probe (read-only): what auth.sessions holds (column names and counts only, no personal data)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
print("T cols", c.execute("select column_name, data_type from information_schema.columns where table_schema='auth' and table_name='sessions' order by ordinal_position").fetchall())
print("T counts", c.execute("select count(*), count(distinct user_id), max(n) from (select user_id, count(*) n from auth.sessions group by 1) x, auth.sessions s where false or true limit 1").fetchone() if False else c.execute("select count(*), count(distinct user_id) from auth.sessions").fetchone())
print("T per_user", c.execute("select n, count(*) from (select user_id, count(*) n from auth.sessions group by 1) x group by 1 order by 1").fetchall())
print("T rt", c.execute("select column_name from information_schema.columns where table_schema='auth' and table_name='refresh_tokens'").fetchall())
print("T fk", c.execute("select confdeltype from pg_constraint where conrelid='auth.refresh_tokens'::regclass and contype='f' and confrelid='auth.sessions'::regclass").fetchall())
