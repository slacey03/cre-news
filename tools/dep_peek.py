"""Probe (read-only): member sign-up and login counts (no emails printed)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
one = lambda s: c.execute(s).fetchone()
print("T accounts", one("select count(*), count(*) filter (where created_at >= now()-interval '30 days'), count(*) filter (where created_at >= now()-interval '7 days') from auth.users"))
print("T logged in", one("select count(*) filter (where last_sign_in_at >= now()-interval '7 days'), count(*) filter (where last_sign_in_at >= now()-interval '30 days'), count(*) filter (where last_sign_in_at is null) from auth.users"))
print("T by week", c.execute("select to_char(date_trunc('week', created_at),'MM-DD'), count(*) from auth.users group by 1 order by 1 desc limit 8").fetchall())
for t in ("trials", "members", "saved_searches", "watch_stars", "watch_areas", "email_prefs"):
    try: print("T", t, one(f"select count(*) from {t}"))
    except Exception as e: c.rollback(); print("T", t, "n/a")
try: print("T trials status", c.execute("select status, count(*) from trials group by 1").fetchall())
except Exception: c.rollback()
