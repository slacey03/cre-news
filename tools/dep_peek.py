"""Probe (read-only): other plans on/near the ALDI Maxatawny parcel."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for k, d, b in c.execute("""select municipality_key, meeting_date, body from documents where body ~* '(fanelli|sharadin|63544318326402|5443-18-32)' order by meeting_date""").fetchall():
    for m in re.finditer(r"fanelli|sharadin|63544318326402|5443-18-32", b, re.I):
        print("T", k, d, "|", re.sub(r"\s+", " ", b[max(0, m.start()-350): m.end()+450])); break
for r in c.execute("""select name, municipality, stage, last_seen from pipeline where (name ~* 'fanelli|sharadin' or request ~* 'fanelli|sharadin' or applicant ~* 'fanelli' or owner ~* 'fanelli')""").fetchall(): print("T P", r)
