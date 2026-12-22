"""Probe (read-only): AI reading cost per document, last 30 days."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
print("T batches30", c.execute("select count(*), round(sum(cost)::numeric,2), sum(jsonb_array_length(coalesce(items,'[]'::jsonb))) from extract_batches where coalesce(finished_at, submitted_at) > now()-interval '30 days'").fetchone() if False else "")
try:
    cols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='extract_batches'").fetchall()]
    print("T cols", cols)
    print("T b30", c.execute("select count(*), round(sum(cost)::numeric,2) from extract_batches where coalesce(finished_at, submitted_at) > now()-interval '30 days'").fetchone())
except Exception as e: c.rollback(); print("ERR", e)
print("T read30", c.execute("select count(*) from documents where extracted_at > now()-interval '30 days'").fetchone())
print("T new30", c.execute("select count(*) from documents where meeting_date > current_date-30").fetchone())
print("T docs12mo", c.execute("select count(*) from documents where meeting_date > current_date-365").fetchone())
