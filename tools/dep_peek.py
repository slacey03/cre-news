"""Probe: archive towns quick test; AI cost per document."""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c=connect(); q=lambda s: c.execute(s).fetchall()
print("BC", q("select column_name,data_type from information_schema.columns where table_name='extract_batches'"))
print("COST30", q("select round(sum(cost)::numeric,2), count(*), min(coalesce(finished_at,submitted_at))::date::text from extract_batches where coalesce(finished_at,submitted_at) > now()-interval '30 days'"))
print("COSTALL", q("select round(sum(cost)::numeric,2), count(*) from extract_batches"))
print("EXTRACTED", q("select count(*) filter (where extracted_at is not null), count(*) filter (where extracted_at > now()-interval '10 days'), count(*) filter (where extracted_at is null), count(*) from documents"))
print("COST10", q("select round(sum(cost)::numeric,2) from extract_batches where coalesce(finished_at,submitted_at) > now()-interval '10 days'"))
print("DAILY NEW", q("select loaded_at::date::text, count(*) from documents where loaded_at > now()-interval '9 days' group by 1 order by 1"))
print("DOCS12", q("select count(*), count(distinct municipality_key) from documents where meeting_date >= current_date-365"))
sys.stdout.flush()
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract; LOOKBACK_DAYS=35 timeout 420 python -u collectors/pagewatch.py manheim-lancaster swarthmore-delaware 2>/dev/null",shell=True)
