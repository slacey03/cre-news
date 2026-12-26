"""Probe: AI cost per document (last 30/60 days) and PA document volume."""
import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s: c.execute(s).fetchall()
print("BATCH30", q("select count(*), sum(cost), sum(input_tokens), sum(output_tokens) from extract_batches where submitted_at > now() - interval '30 days'"))
print("COLS", q("select column_name from information_schema.columns where table_name='extract_batches'"))
print("EXTRACTED30", q("select count(*) from documents where extracted_at > now() - interval '30 days'"))
print("DOCS12MO", q("select count(*) from documents where meeting_date >= current_date - 365"))
print("NEWDOCS30", q("select count(*) from documents where meeting_date >= current_date - 30"))
