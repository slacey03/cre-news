import sys, json
sys.path.insert(0, "tools")
from db import connect
c = connect()
for pid in ['5214c5b0a14e11bb', 'a1fa95c1258b1919', '3bfc59e195ca7077']:
    r = c.execute("select name, applicant, use, units, parcel, timeline from pipeline where id=%s", (pid,)).fetchone()
    print("P", pid, r[:5])
    for t in r[5]:
        print("   T", t.get("date"), t.get("board"), str(t.get("document_id"))[:30], (t.get("request") or "")[:220])
