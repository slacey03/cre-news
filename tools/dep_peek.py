"""Probe: final numbers."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c=connect(); q=lambda s: c.execute(s).fetchall()
print("PLANS",q("select count(*),count(distinct project_id) from plan_links"))
print("TOWNS",q("select count(distinct municipality_key) from documents where meeting_date >= current_date-365"))
print("NEWTOWN PLANS",q("select split_part(document_id,'/',1), count(distinct project_id) from plan_links where split_part(document_id,'/',1) ~ '^(upper-darby|moon|ferguson|north-strabane|pine-alleg|richland|easttown|south-middleton|manheim-lan|swarthmore|west-brandy|jenkintown|swatara|archbald)|-plans$' group by 1 order by 2 desc"))
print("NEWTOWN PROJ",q("select count(*) from pipeline where municipality_key in ('upper-darby-delaware','moon-allegheny','ferguson-centre','north-strabane-washington','pine-allegheny','richland-allegheny','easttown-chester','south-middleton-cumberland','manheim-lancaster','swarthmore-delaware','west-brandywine-chester','jenkintown-montgomery')"))
print("PARTIES",q("select round(sum(cost)::numeric,2) from parties_batches"))
print("TODAY AI",q("select round(sum(cost)::numeric,2) from extract_batches where coalesce(finished_at,submitted_at)::date=current_date"))
m=lambda s: re.sub(r'\S+@\S+|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}','[x]',str(s))
for r in q("select l.document_id,p.name,count(*),min(l.how) from plan_links l join pipeline p on p.id=l.project_id where split_part(l.document_id,'/',1) ~ '^(west-brandy|jenkintown|swatara|archbald)|-plans$' group by 1,2 order by 1"): print("P",m(r))
