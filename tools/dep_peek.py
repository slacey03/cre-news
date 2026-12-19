"""Probe (read-only): why Lehigh Valley plan sheets don't attach to projects."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
from plan_sheets import match_score
c = connect()
sheets = c.execute("""select s.document_id, s.page, s.text, d.municipality_key, d.board, d.kind, d.meeting_date, left(d.url,90)
   from plan_sheets s join documents d on d.id = s.document_id join municipalities m on m.key = d.municipality_key
   where m.county in ('Lehigh','Northampton')""").fetchall()
print("T sheets", len(sheets))
docs = sorted({s[0] for s in sheets})
projs = {}
for pid, name, address, applicant, owner, parcel, doc in c.execute("""select p.id::text, p.name, p.address, p.applicant, p.owner, p.parcel, t->>'document_id'
     from pipeline p, jsonb_array_elements(p.timeline) t where t->>'document_id' = any(%s)""", (docs,)).fetchall():
    projs.setdefault(doc, {})[pid] = dict(name=name, address=address, applicant=applicant, owner=owner, parcel=parcel)
reasons = collections.Counter(); bydoc = collections.defaultdict(list)
for doc, page, text, mk, board, kind, md, url in sheets:
    cands = projs.get(doc, {})
    tl = len((text or "").strip())
    if not cands: r = "document has no projects"
    elif not tl: r = "no text on sheet (scan) + %s projects" % ("1" if len(cands)==1 else "several")
    else:
        sc = sorted(((match_score(text, p)[0], match_score(text, p)[1], p["name"]) for p in cands.values()), key=lambda x: -x[0])
        best = sc[0]; second = sc[1][0] if len(sc) > 1 else -1
        r = "matched" if best[0] >= 4 and best[0] > second else ("tie" if best[0] >= 4 else "weak match (<4)")
        bydoc[doc].append((page, best[0], second, best[1][:60], best[2][:50], (text or "")[:160].replace("\n", " ")))
    reasons[r] += 1
    bydoc.setdefault(doc, [])
print("T reasons", dict(reasons))
n = 0
for doc, rows in bydoc.items():
    meta = next(s for s in sheets if s[0] == doc)
    print("T DOC", meta[3], meta[4], meta[5], meta[6], meta[7], "| projects in doc:", len(projs.get(doc, {})), [p["name"][:40] for p in list(projs.get(doc, {}).values())[:4]])
    for r in rows[:2]:
        print("T    ", r)
    n += 1
    if n >= 18: break
