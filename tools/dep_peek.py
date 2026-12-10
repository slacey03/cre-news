import sys, collections
sys.path.insert(0, "tools")
from db import connect
c = connect()
base = "from documents where meeting_date >= current_date - 730 and url like 'http%%'"
print("ALL24", c.execute("select count(*), sum(pages) " + base).fetchone())
print("PAGES", c.execute("select case when pages is null then 'null' when pages<=2 then '1-2' when pages<=5 then '3-5' when pages<=15 then '6-15' when pages<=50 then '16-50' else '51+' end b, count(*), sum(pages) " + base + " group by 1 order by 1").fetchall())
print("KIND3", c.execute("select kind, count(*), sum(pages) " + base + " and pages >= 3 group by 1 order by 2 desc").fetchall())
print("PDFISH", c.execute("select count(*) " + base + " and pages >= 3 and (url ~* '\\.pdf' or url ~* 'ViewFile|DocumentCenter|download|GetFile|Blob')").fetchone())
print("PROJDOCS", c.execute("select count(distinct d.id), sum(d.pages) from documents d where d.meeting_date >= current_date - 730 and d.pages >= 3 and exists (select 1 from projects p where p.document_id = d.id)").fetchone())
print("PROJDOCS_MIN", c.execute("select count(distinct d.id) from documents d where d.meeting_date >= current_date - 730 and d.pages >= 3 and d.kind <> 'minutes' and exists (select 1 from projects p where p.document_id = d.id)").fetchone())
