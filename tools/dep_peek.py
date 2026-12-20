"""Probe: would OCR of text-poor plan sheets let them match projects?"""
import os, sys, re, time, subprocess
sys.path.insert(0, os.path.dirname(__file__))
subprocess.run("sudo apt-get install -y -qq tesseract-ocr >/dev/null 2>&1", shell=True)
from db import connect
import requests, pymupdf as fitz, pytesseract
from PIL import Image
import plan_sheets as ps
c = connect()
docs = c.execute("""
with ld as (select distinct document_id from plan_links)
select s.document_id, array_agg(s.page order by s.page), d.url from plan_sheets s join documents d on d.id = s.document_id
 where s.document_id not in (select document_id from ld) and length(coalesce(s.text,'')) < 120
 group by 1, 3 order by random() limit 14""").fetchall()
Image.MAX_IMAGE_PIXELS = None
tot_sheets = tot_time = 0; hits = {}
for doc, pages, url in docs:
    cands = {pid: dict(name=n, address=a, applicant=ap, owner=o, parcel=pa) for pid, n, a, ap, o, pa in c.execute("""
        select p.id::text, p.name, p.address, p.applicant, p.owner, p.parcel from pipeline p, jsonb_array_elements(p.timeline) t
        where t->>'document_id' = %s""", (doc,)).fetchall()}
    if not cands: continue
    if not ps.allowed(url): print("ROBOTS", doc); continue
    try:
        body = requests.get(url, timeout=90, headers={"User-Agent": ps.UA}).content
        pdf = fitz.open(stream=body, filetype="pdf")
    except Exception as e:
        print("ERR", doc, e); continue
    for p in pages[:6]:
        page = pdf[p - 1]
        t0 = time.time()
        long = max(page.rect.width, page.rect.height)
        zoom = min(4500 / long, 200 / 72)
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False, colorspace=fitz.csGRAY)
        img = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        txt = pytesseract.image_to_string(img, config="--psm 11")
        dt = time.time() - t0; tot_time += dt; tot_sheets += 1
        scored = sorted(((ps.match_score(txt, pr), pid) for pid, pr in cands.items()), key=lambda x: -x[0][0])
        (best, why), pid = scored[0]
        second = scored[1][0][0] if len(scored) > 1 else -1
        ok = best >= 4 and best > second
        if ok: hits.setdefault(doc, set()).add(pid)
        print(f"SHEET {doc} p{p} {pix.width}x{pix.height} {dt:.1f}s chars={len(txt)} ncand={len(cands)} best={best} 2nd={second} {'MATCH ' + why if ok else ''}")
print("TOTAL sheets", tot_sheets, "secs", round(tot_time), "docs matched", len(hits), "projects", sum(len(v) for v in hits.values()))
