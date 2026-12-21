"""Probe: daily check."""
import os, sys, re, collections
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
q = lambda s, *a: c.execute(s, a).fetchall()
def sec(t, f):
    try: print("##", t, f())
    except Exception as e:
        c.rollback(); print("##", t, "ERR", str(e)[:200])
sec("plans", lambda: q("select count(*), count(distinct project_id) from plan_links"))
sec("left", lambda: q("""select count(*) from documents d where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)')
   and coalesce(d.kind,'') <> 'minutes' and d.url like 'http%%' and not exists (select 1 from plan_docs x where x.document_id=d.id and coalesce(x.detector,1) >= 2)"""))
sec("plan_docs status", lambda: q("select split_part(status,' ',1), count(*) from plan_docs group by 1 order by 2 desc"))
sec("unlinked", lambda: q("""select case when p.n is null then 'doc not in any project' when coalesce(length(s.text),0)<200 then 'no text' else 'text, no match' end, count(*), count(distinct s.document_id)
  from plan_sheets s left join (select distinct t->>'document_id' n from pipeline, jsonb_array_elements(timeline) t) p on p.n=s.document_id
  where not exists (select 1 from plan_links l where l.document_id=s.document_id and l.page=s.page) group by 1"""))
sec("projects", lambda: q("select count(*), count(*) filter (where last_seen >= current_date-365) from pipeline"))
sec("parties", lambda: q("""select count(*), count(*) filter (where x.pipeline_id is null), count(*) filter (where x.checked_at < p.last_seen), count(*) filter (where p.last_seen > current_date) from pipeline p left join project_parties x on x.pipeline_id=p.id
  where coalesce(p.category,'') not in ('residential minor','zoning text or map amendment','property maintenance','historic review')"""))
sec("parties orphans", lambda: q("select count(*) from project_parties x where not exists (select 1 from pipeline p where p.id=x.pipeline_id)"))
sec("parties batches", lambda: q("select submitted_at::date::text, status, cost::float, (select count(*) from jsonb_object_keys(items)) from parties_batches order by submitted_at"))
sec("parties repeats", lambda: q("select k, count(*) from (select e.value, count(*) k from parties_batches b, jsonb_each_text(b.items) e group by 1) z group by 1"))
sec("extract cost 7d", lambda: q("select coalesce(finished_at,submitted_at)::date::text, round(sum(cost)::numeric,2), count(*) from extract_batches where coalesce(finished_at,submitted_at) > now()-interval '10 days' group by 1 order by 1"))
sec("same-site towns", lambda: q("select municipality_key, count(*), min(meeting_date)::text, max(meeting_date)::text from documents where municipality_key in ('plum-venango','plum-allegheny','pine-armstrong','pine-allegheny') group by 1"))
sec("same-site projects", lambda: q("select municipality, county, count(*) from pipeline where (municipality ilike 'plum%%' or municipality ilike 'pine town%%') group by 1,2"))
print("## COUNTY CHECK")
own = collections.defaultdict(collections.Counter); meta = {}
CO = set("""Adams Allegheny Armstrong Beaver Bedford Berks Blair Bradford Bucks Butler Cambria Cameron Carbon Centre Chester Clarion Clearfield Clinton Columbia Crawford Cumberland Dauphin Delaware Elk Erie Fayette Forest Franklin Fulton Greene Huntingdon Indiana Jefferson Juniata Lackawanna Lancaster Lawrence Lebanon Lehigh Luzerne Lycoming McKean Mercer Mifflin Monroe Montgomery Montour Northampton Northumberland Perry Philadelphia Pike Potter Schuylkill Snyder Somerset Sullivan Susquehanna Tioga Union Venango Warren Washington Wayne Westmoreland Wyoming York""".split())
for key, name, county, m in c.execute("""select municipality_key, municipality, county, (select array_agg(x[1]) from regexp_matches(left(body,60000), '([A-Z][A-Za-z]+) County', 'g') x)
     from documents where body is not null and meeting_date >= current_date - 400"""):
    meta[key] = (name, county); own[key].update(w for w in set(m or []) if w in CO)
for k in sorted(own):
    cnt = own[k]; co = meta[k][1]
    if cnt and cnt.most_common(1)[0][0].lower() != (co or '').lower() and cnt.most_common(1)[0][1] > 2 * cnt.get(co, 0):
        print("CC", k, meta[k], cnt.most_common(4))
