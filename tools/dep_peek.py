"""Probe (read only): AI cost per document read."""
import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
for m in ["2026-11", "2026-12"]:
    cost = c.execute("select coalesce(sum(cost),0) from extract_batches where to_char(coalesce(finished_at, submitted_at),'YYYY-MM')=%s", (m,)).fetchone()[0]
    n = c.execute("select count(*) from documents where to_char(extracted_at,'YYYY-MM')=%s", (m,)).fetchone()[0]
    print("COST", m, float(cost), n, round(float(cost)/max(n,1), 4))
