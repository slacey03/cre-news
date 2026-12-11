import sys, io, re, time, base64, random, urllib.robotparser
from urllib.parse import urljoin, urlparse
sys.path.insert(0, "tools")
import requests, pymupdf
from bs4 import BeautifulSoup
import plan_sheets as ps
from db import connect
UA = "ZoningTrack (zoningtrack.com)"
def get(u):
    r = requests.get(u, timeout=150, headers={"User-Agent": UA}); return r.content if r.content[:4] == b"%PDF" else None
srcs = []
lv = BeautifulSoup(requests.get("https://lvpc.org/lvpc-meetings", timeout=60, headers={"User-Agent": UA}).text, "html.parser")
lvl = [urljoin("https://lvpc.org/", a["href"]) for a in lv.find_all("a", href=True) if re.search(r"wsimg|downloads|\.pdf", a["href"], re.I)]
for u in lvl[1:4]: srcs.append(("LVPC", u))
lc = BeautifulSoup(requests.get("https://lancastercountyplanning.org/AgendaCenter", timeout=60, headers={"User-Agent": UA}).text, "html.parser")
lcl = [urljoin("https://lancastercountyplanning.org/", a["href"]) for a in lc.find_all("a", href=True) if "ViewFile/Agenda" in a["href"]]
for u in lcl[:2]: srcs.append(("Lancaster", u))
srcs.append(("Chester", "https://www.chescoplanning.org/AboutUs/BoardPackets/2026/04-April.pdf"))
c = connect()
random.seed(21)
rows = c.execute("""select d.id, d.url from documents d join plan_docs p on p.document_id = d.id
   where p.status = 'ok' and coalesce(p.sheets,0) = 0 and d.pages >= 8 order by random() limit 15""").fetchall()
for i, u in rows: srcs.append(("Ours:" + i.split("/")[0], u))
kept_imgs = []
SW = set("the of and to a in is for with that on as be by this will are or from at it an which have has was were shall not".split())
def feats(page):
    import numpy as np
    t = page.get_text().split(); n = max(1, len(t))
    sw = sum(1 for w in t if w.lower() in SW) / n
    dig = sum(1 for w in t if any(c.isdigit() for c in w)) / n
    z = 1000 / max(page.rect.width, page.rect.height)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z), colorspace=pymupdf.csGRAY, alpha=False)
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width) < 128
    rows = a.mean(1); blank_rows = (rows < 0.003).mean()
    def runs(m, L):
        c = 0
        for line in m:
            r = 0
            for v in line:
                r = r + 1 if v else 0
                if r == L: c += 1
        return c
    vlong = runs(a.T[::4], 60); hlong = runs(a[::4], 120)
    return f"sw={sw:.2f} dig={dig:.2f} blank_rows={blank_rows:.2f} vlong={vlong} hlong={hlong} words={n}"
for name, u in srcs:
    t = time.time()
    try:
        b = get(u)
        if not b: print("SRC", name, "not pdf"); continue
        doc = pymupdf.open(stream=b, filetype="pdf")
        keep = []; reasons = {}
        for i, page in enumerate(doc):
            w, h = page.rect.width, page.rect.height
            if max(w, h) >= ps.MIN_LONG_SIDE: ok, why = ps.is_drawing(page)
            else: ok, why = ps.is_reduced_plan(page)
            if ok: keep.append((i, why))
            if ok or (name == "LVPC" and (i + 1) in (20, 62, 64)): print("FEAT", name, i + 1, ok, why[:60], feats(page))
        print("SRC", name, "pages", len(doc), "kept", len(keep), "secs", round(time.time() - t), "|", [f"p{i+1}:{w[:28]}" for i, w in keep[:6]])
        for i, why in keep[:3]:
            pg = doc[i]; z = 420 / max(pg.rect.width, pg.rect.height)
            pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
            kept_imgs.append((name, i + 1, why, base64.b64encode(pix.tobytes("jpeg", jpg_quality=55)).decode()))
    except Exception as e: print("SRC", name, "err", str(e)[:80])
    time.sleep(2)
random.shuffle(kept_imgs)
for name, pno, why, b64 in kept_imgs[:30]: print("IMG", name, pno, why, "B64:" + b64)
