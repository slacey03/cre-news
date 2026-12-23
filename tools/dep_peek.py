"""Probe: plan coverage, recent plan links, North Franklin pages, Red Hill images."""
import sys, os, re, io, requests, psycopg
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, a=(): c.execute(s, a).fetchall()
print("COVER", q("select count(*), count(distinct project_id) from plan_links"))
print("DOCS", q("select status, count(*) from plan_docs group by 1 order by 2 desc limit 12"))
print("SHEETS_TODAY", q("select count(*), count(distinct document_id) from plan_sheets where created_at > now() - interval '30 hours'"))
for r in q("""select l.project_id, l.document_id, l.page, l.label, l.how, s.w, s.h, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),220), s.created_at
              from plan_links l join plan_sheets s using (document_id, page)
              where s.created_at > now() - interval '30 hours' order by random() limit 25"""):
    print("LINK", r)
for u in ["https://northfranklin.org/", "https://northfranklin.org/sitemap.xml", "https://northfranklin.org/wp-sitemap.xml", "https://northfranklin.org/meeting-minutes/"]:
    try:
        r = requests.get(u, timeout=30, headers={"User-Agent": UA}); print("NF", u, r.status_code, len(r.text))
        s = BeautifulSoup(r.text, "html.parser")
        for a in s.find_all(["a", "loc"]):
            h = a.get("href") or a.get_text()
            t = " ".join(a.get_text(" ", strip=True).split())[:60]
            if re.search(r"minute|agenda|meeting|planning|zoning|sitemap", h + t, re.I): print("   ", t, urljoin(u, h))
    except Exception as e: print("NF ERR", u, e)
for u in ["https://www.redhillborough.org/DocumentCenter/View/448", "https://www.redhillborough.org/DocumentCenter/View/458"]:
    r = requests.get(u, timeout=60, headers={"User-Agent": UA})
    from PIL import Image
    im = Image.open(io.BytesIO(r.content)); print("RH", u, r.headers.get("content-type"), len(r.content), im.size, im.info.get("dpi"))
    import pytesseract; print("   OCR", " ".join(pytesseract.image_to_string(im).split())[:300])
