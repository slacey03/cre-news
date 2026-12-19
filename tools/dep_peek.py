"""Probe (read-only): ALDI Maxatawny timeline + address mentions."""
import os, sys, re, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
p = c.execute("select id, request, stage, status, outcome, timeline, applicant, owner, square_feet, acres, parcel from pipeline where name='ALDI Inc' and municipality='Maxatawny Township'").fetchone()
print("T", p[0], "|", p[1], "|", p[2], p[3], p[4], "|", p[6], p[7], p[8], p[9], p[10])
for t in p[5]: print("T TL", t.get("date"), t.get("board"), "|", (t.get("request") or "")[:120], "|", (t.get("outcome") or "")[:100])
for (b,) in c.execute("select body from documents where municipality_key='maxatawny-berks' and body ilike '%aldi%' order by meeting_date").fetchall():
    for m in re.finditer(r"aldi", b, re.I):
        print("T X", re.sub(r"\s+", " ", b[max(0, m.start()-200): m.end()+250])); break
