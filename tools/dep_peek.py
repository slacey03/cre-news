import sys, json, collections, random, subprocess, io
sys.path.insert(0, "tools")
from db import connect
c = connect()
ids = [r[0] for r in c.execute("select id from documents where body is not null order by id").fetchall()]
print("DOCS", len(ids))
SQL = r"""select id, municipality_key, county, kind, board, meeting_date::text, pages, url, title,
  body ~* 'sheet\s+[0-9]{1,2}\s+of\s+[0-9]{1,2}' as s_sheet,
  body ~* 'scale\s*[:=]?\s*1\s*(["”]|in\.?|inch)\s*=\s*[0-9]+' as s_scale,
  body ~* '(site|zoning)\s+data|zoning\s+(requirements|schedule)|lot\s+area\s+(required|provided)|required\s+provided' as s_data,
  body ~* 'sketch\s+plan' as s_sketch,
  body ~* '(professional\s+engineer|registered\s+(professional\s+)?(engineer|land\s+surveyor)|p\.e\.\s*(no|#|lic))' as s_pe,
  body ~* '(review\s+letter|we\s+have\s+reviewed|our\s+review|please\s+be\s+advised)' as s_letter
 from documents where id = any(%s)"""
rows = []
for i in range(0, len(ids), 150):
    rows += c.execute(SQL, (ids[i:i+150],)).fetchall()
F = ["id","mkey","county","kind","board","date","pages","url","title","sheet","scale","data","sketch","pe","letter"]
D = [dict(zip(F, r)) for r in rows]
for d in D:
    d["strong"] = d["sheet"] and d["scale"] and (d["data"] or d["pe"])
    d["likely"] = (d["sheet"] and d["scale"]) or (d["scale"] and d["data"])
print("FLAGS", {k: sum(1 for d in D if d[k]) for k in ["sheet","scale","data","sketch","pe","strong","likely"]})
print("KIND", collections.Counter(d["kind"] for d in D if d["likely"]).most_common(10))
print("KINDALL", collections.Counter(d["kind"] for d in D).most_common(10))
lik = {d["id"] for d in D if d["likely"]}; strong = {d["id"] for d in D if d["strong"]}
# projects covered
pr = c.execute("select document_id, municipality_key from projects where document_id = any(%s)", (list(lik),)).fetchall()
print("PROJROWS", len(pr), "DOCS_WITH_PROJECTS", len({p[0] for p in pr}))
# pipeline projects whose timeline includes a likely doc
pcount = c.execute("""select count(distinct p.id), count(distinct p.id) filter (where exists (select 1 from jsonb_array_elements(p.timeline) t where t->>'document_id' = any(%s)))
  from pipeline p where p.id not like 'news:%%'""", (list(strong),)).fetchone()
pl = c.execute("""select count(distinct p.id) from pipeline p, jsonb_array_elements(p.timeline) t where t->>'document_id' = any(%s)""", (list(lik),)).fetchone()
print("PIPELINE total/strong", pcount, "likely", pl)
cty = collections.Counter((d["county"] or "?") for d in D if d["likely"]); allc = collections.Counter((d["county"] or "?") for d in D)
print("COUNTY", [(k, v, allc[k]) for k, v in cty.most_common(30)])
print("MUNIS_WITH", len({d["mkey"] for d in D if d["likely"]}), "OF", len({d["mkey"] for d in D}))
recent = [d for d in D if d["likely"] and (d["date"] or "") >= "2026-06-01"]
print("RECENT_LIKELY", len(recent))
# sample for PDF check
random.seed(7)
samp = random.sample([d for d in D if d["strong"] and (d["url"] or "").startswith("http")], 12) + random.sample([d for d in D if d["likely"] and not d["strong"] and (d["url"] or "").startswith("http")], 8)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pypdf"], check=False)
import requests, time
from pypdf import PdfReader
for d in samp:
    res = "?"
    try:
        r = requests.get(d["url"], timeout=60, headers={"User-Agent": "ZoningTrack (zoningtrack.com)"})
        if r.ok and r.content[:4] == b"%PDF":
            pdf = PdfReader(io.BytesIO(r.content))
            sizes = [(float(p.mediabox.width), float(p.mediabox.height)) for p in pdf.pages]
            big = sum(1 for w, h in sizes if max(w, h) >= 1200)   # >= ~17 in: drawing sheet
            res = f"pages={len(sizes)} oversized={big}"
        else:
            res = f"http {r.status_code} {r.headers.get('content-type','')[:30]}"
    except Exception as e:
        res = "err " + str(e)[:60]
    print("SAMPLE", "STRONG" if d["strong"] else "likely", d["county"], d["mkey"], d["kind"], d["date"], "|", res, "|", (d["title"] or "")[:60])
    time.sleep(2)
