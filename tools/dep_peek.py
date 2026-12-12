"""Probe: limerick packet sheets text."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
conn = connect()
for doc in ["limerick-montgomery/agenda_10272026-654", "limerick-montgomery/agenda_08182026-641", "peters-washington/agenda73c7235f8270"]:
    print("##", doc)
    for r in conn.execute("""select l.page, l.score, l.label, l.project_id, s.w, s.h, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),160)
                             from plan_links l join plan_sheets s using (document_id, page) where l.document_id=%s order by l.page limit 22""", (doc,)).fetchall():
        print("  ", r)
