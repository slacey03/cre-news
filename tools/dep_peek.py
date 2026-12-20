"""Probe: plan sheets not linked to projects."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
rows = c.execute("""
with sd as (select document_id, count(*) n, max(score) ms from plan_sheets group by 1),
 ld as (select document_id, count(*) nl, count(distinct project_id) np from plan_links group by 1),
 pc as (select t->>'document_id' d, count(distinct p.id) ncand from pipeline p, jsonb_array_elements(p.timeline) t group by 1)
select sd.document_id, sd.n, sd.ms, coalesce(ld.nl,0), coalesce(ld.np,0), coalesce(pc.ncand,0)
from sd left join ld using (document_id) left join pc on pc.d = sd.document_id""").fetchall()
nolink = [r for r in rows if r[3] == 0]
print("DOCS", len(rows), "unlinked docs", len(nolink), "of which no candidate projects", sum(1 for r in nolink if r[5] == 0), "sheets in those", sum(r[1] for r in nolink if r[5] == 0))
print("unlinked docs WITH candidates", sum(1 for r in nolink if r[5] > 0), "sheets", sum(r[1] for r in nolink if r[5] > 0))
import collections
cnt = collections.Counter(r[0].split('/')[0] for r in nolink if r[5] == 0)
print("NOCAND by town", cnt.most_common(25))
# documents with no candidates: are they in documents table w/ projects table rows?
for r in sorted([r for r in nolink if r[5] == 0], key=lambda r: -r[1])[:15]:
    d = r[0]
    pr = c.execute("select count(*) from projects where document_id=%s", (d,)).fetchone()[0]
    dd = c.execute("select meeting_date, board, kind, url from documents where id=%s", (d,)).fetchone()
    print("NC", d, r[1], "projects_rows", pr, dd)
# docs with candidates but unlinked: show sample sheet text + candidate names
for r in sorted([r for r in nolink if r[5] > 0], key=lambda r: -r[1])[:12]:
    d = r[0]
    names = c.execute("select p.name, p.address from pipeline p, jsonb_array_elements(p.timeline) t where t->>'document_id'=%s limit 6", (d,)).fetchall()
    txt = c.execute("select left(regexp_replace(coalesce(text,''),'\\s+',' ','g'),250) from plan_sheets where document_id=%s order by score desc limit 1", (d,)).fetchone()[0]
    print("WC", d, r[1], "cands", r[5], names, "|", txt)
