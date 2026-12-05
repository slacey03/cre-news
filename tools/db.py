"""Shared Supabase Postgres connection (parses SUPABASE_DB_URL by hand so any password symbols work)."""
import os, sys
import psycopg


def connect():
    url = os.environ.get("SUPABASE_DB_URL", "").strip()
    if not url.startswith(("postgresql://", "postgres://")):
        sys.exit(f"SUPABASE_DB_URL must start with postgresql:// (present={bool(url)})")
    rest = url.split("://", 1)[1]
    cred, _, hostpart = rest.rpartition("@")
    user, _, pw = cred.partition(":")
    hostport, _, dbname = hostpart.partition("/")
    host, _, port = hostport.partition(":")
    dbname = dbname.split("?")[0] or "postgres"
    tries = [pw] + ([pw[1:-1]] if pw.startswith("[") and pw.endswith("]") else [])
    for i, p in enumerate(tries):
        try:
            return psycopg.connect(host=host, port=int(port or 5432), dbname=dbname, user=user, password=p,
                                   sslmode="require", prepare_threshold=None, connect_timeout=30)
        except psycopg.OperationalError as e:
            print(f"DB connect attempt {i+1} failed: {(str(e).replace(p, '***') if p else str(e))[:300]}")
    sys.exit(1)


def run_ddl(conn, sql, tries=150, wait=15):
    """Run table changes without stalling the site: wait at most 4s for a lock, then step aside and retry.
    (A lock request that waits makes every dashboard read queue up behind it.)"""
    import time, psycopg
    for attempt in range(tries):
        try:
            conn.execute("set statement_timeout = '10min'"); conn.execute("set lock_timeout = '4s'")
            conn.execute(sql); conn.commit()
            conn.execute("set lock_timeout = 0"); conn.commit(); return
        except (psycopg.errors.LockNotAvailable, psycopg.errors.DeadlockDetected):
            conn.rollback(); print(f"  tables busy, retrying ({attempt + 1})"); time.sleep(wait)
    raise SystemExit("tables stayed busy; try again later")
