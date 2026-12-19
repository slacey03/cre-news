"""Probe (read-only): ALDI Maxatawny in Berks County Planning Commission reports and other docs."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for k, d, u, b in c.execute("""select municipality_key, meeting_date, left(url,110), body from documents
   where body ~* 'aldi' and body ~* 'maxatawny' and municipality_key not like 'maxatawny%' order by meeting_date""").fetchall():
    for m in re.finditer(r"aldi", b, re.I):
        w = re.sub(r"\s+", " ", b[max(0, m.start()-500): m.end()+700])
        if re.search("maxatawny", w, re.I):
            print("T", k, d, u); print("T   ", w); break
