"""Probe: matching dry run 3 + collect two plan pages."""
import os, sys, contextlib, subprocess, collections
sys.path.insert(0, os.path.dirname(__file__)); sys.argv=[sys.argv[0]]
from db import connect
import plan_sheets as P
c=connect(); before={r[0] for r in c.execute("select project_id from plan_links").fetchall()}; n0=c.execute("select count(*) from plan_links").fetchone()[0]; c.commit()
class W:
    execute=lambda s,*a: c.execute(*a); cursor=lambda s: c.cursor(); commit=lambda s: None; transaction=lambda s: contextlib.nullcontext()
P.assign(W())
L=c.execute("select l.project_id,l.document_id,l.page,p.name from plan_links l join pipeline p on p.id=l.project_id where l.how like 'posted by%'").fetchall()
print("POSTED",len(L),len({x[0] for x in L}),"new projects",sorted({(x[1].split('/')[0],x[3]) for x in L if x[0] not in before})[:40]); print("WAS",n0,len(before))
print("CAND", len(c.execute(P.CANDIDATES,(P.DETECTOR,400)).fetchall()))
c.rollback()
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract; timeout 400 python -u collectors/pagewatch.py downingtown-chester-plans limerick-montgomery-plans patton-centre-plans buckingham-bucks-plans 2>&1 | cut -c1-250 | tail -40; head -c 300 data/downingtown-chester-plans/text/*.txt | head -40",shell=True)
