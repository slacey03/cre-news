"""
Plan sheets: find the site/sketch/land-development plan drawings inside the PDFs ZoningTrack has already collected,
and save a preview image of each, so members see the plan on the project.

How a plan sheet is recognized: by page size. Engineering drawings are printed on oversized sheets (11x17 and up:
24x36, 30x42...), so any page whose long side is >= ~16.7 in (1200 pt) is treated as a drawing. This works even when
the drawing has no readable text. Letter/legal pages (agenda text, letters, reports) are ignored.

- Which PDFs: agendas, packets, county reviews, decisions (not minutes) with 3+ pages from the last 24 months;
  those already tied to a project first, newest first. Each PDF is checked once (plan_docs table).
- Politeness: robots.txt is respected for every host, one request at a time, a pause between downloads.
- Previews: JPEG, ~1600 px wide, at most 12 sheets per PDF, saved to the private 'plans' storage bucket.
  Only signed-in members can view them (storage policy in db/access.sql). The original stays on the town's site and
  is always linked.

Run: python tools/plan_sheets.py [max_docs]   (time-boxed by PLAN_MINUTES, default 40)
"""
import io, os, re, sys, time, urllib.robotparser
from urllib.parse import urlparse
sys.path.insert(0, os.path.dirname(__file__))
import requests
import psycopg
from db import connect, run_ddl

UA = "ZoningTrack (zoningtrack.com)"
SB_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SB_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
BUCKET = "plans"
MIN_LONG_SIDE = 1200          # points (1/72 in): >= ~16.7 in
MAX_SHEETS = 60       # was 30: long packets hold several projects' plans, and the later ones were left out
DETECTOR = 2          # bump when detection changes: PDFs checked by an older detector are re-checked
MAX_MB = 400          # full plan sets run to 350 MB
WIDTH_PX = 1600
MAX_DOCS = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 400
DEADLINE = time.time() + 60 * int(os.environ.get("PLAN_MINUTES", "40"))

SETUP = """
create table if not exists plan_docs (document_id text primary key, checked_at timestamptz default now(),
  status text, pages int, sheets int, note text);
alter table plan_docs enable row level security;
create table if not exists plan_sheets (document_id text not null, page int not null, w real, h real, path text not null,
  created_at timestamptz default now(), primary key (document_id, page));
alter table plan_sheets enable row level security;
alter table plan_sheets add column if not exists score real default 0;
alter table plan_sheets add column if not exists label text;
alter table plan_sheets add column if not exists text text;
alter table plan_docs add column if not exists detector int default 1;
alter table plan_sheets add column if not exists ocr boolean default false;
create table if not exists plan_links (project_id text not null, document_id text not null, page int not null,
  path text not null, score real, label text, how text, primary key (project_id, document_id, page));
alter table plan_links enable row level security;
"""

CANDIDATES = """
select d.id, d.url, exists (select 1 from projects p where p.document_id = d.id) as linked
  from documents d
 where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.meta->>'plan_post' = 'true' or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)') and coalesce(d.kind, '') <> 'minutes'
   and d.url like 'http%%'
   and not exists (select 1 from plan_docs x where x.document_id = d.id and coalesce(x.detector, 1) >= %s and coalesce(x.note, '') <> '>120 MB'
                     and not (x.sheets = 30 and x.note ~ '^(3[1-9]|[4-9][0-9]|[0-9]{3,}) '))
 order by linked desc, d.meeting_date desc
 limit %s"""

_robots = {}


def allowed(url):
    h = urlparse(url)
    base = f"{h.scheme}://{h.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", timeout=20, headers={"User-Agent": UA})
            rp.parse(r.text.splitlines() if r.ok else [])
        except Exception:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(UA, url)


def ensure_bucket():
    h = {"Authorization": f"Bearer {SB_KEY}", "apikey": SB_KEY}
    r = requests.get(f"{SB_URL}/storage/v1/bucket/{BUCKET}", headers=h, timeout=30)
    if r.status_code == 200:
        return
    r = requests.post(f"{SB_URL}/storage/v1/bucket", headers=h, timeout=30,
                      json={"id": BUCKET, "name": BUCKET, "public": False, "file_size_limit": 5_000_000,
                            "allowed_mime_types": ["image/jpeg"]})
    if r.status_code not in (200, 201) and "already exists" not in r.text:
        raise SystemExit(f"could not create storage bucket: {r.status_code} {r.text[:200]}")


def upload(path, data):
    r = requests.post(f"{SB_URL}/storage/v1/object/{BUCKET}/{path}", data=data, timeout=60,
                      headers={"Authorization": f"Bearer {SB_KEY}", "apikey": SB_KEY,
                               "Content-Type": "image/jpeg", "x-upsert": "true", "cache-control": "31536000"})
    if r.status_code not in (200, 201):
        raise RuntimeError(f"upload {r.status_code} {r.text[:120]}")


def safe(doc_id):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", doc_id)[:180]


# An oversized page is only a drawing if it reads like one: towns also print budgets, bid tabs and reports on 11x17.
PLAN_WORDS = [re.compile(x, re.I) for x in (
    r"\bscale\b", r"\bnorth\b", r"sheet\s*(no\.?\s*)?\d", r"\blegend\b", r"\bproposed\b", r"\bexisting\b|\bex\.\s",
    r"set\s?back", r"right[- ]of[- ]way|r\.o\.w|\br/w\b", r"\bcurb", r"site plan|sketch plan|land development|subdivision|lot line",
    r"\bp\.e\.|professional engineer|land surveyor|registered surveyor", r"zoning (district|data|requirements)",
    r"tax parcel|\bparcel\b|\btmp\b|\bpin\b", r"\bacres?\b|\bac\.|square feet|\bs\.f\.", r"contour|grading|elev\.?\s|benchmark",
    r"\bsite data\b|\bsite notes\b|general notes", r"\bstreet\b|\b(st|rd|ave|pike|hwy)\.?\b")]


KEY_SHEET = re.compile(r"(sketch|site|layout|record|overall|subdivision|land development|lot (line|consolidation)|concept(ual)?|master)\s+plan", re.I)


def rank(page):
    """Higher = more useful to show first: the site/sketch/layout plan beats cover, notes and detail sheets."""
    text = page.get_text()
    words = len(text.split())
    m = KEY_SHEET.search(text)
    score = (3 if m else 0) + (2 if words < 500 else 1 if words < 1200 else -1)
    if re.search(r"general notes|construction details|details?\s+sheet|profiles?\b|erosion|e\s*&\s*s\b", text, re.I) and not m:
        score -= 2
    return score, (m.group(0).title() if m else None)


# Planning-department status tables ("App No. ... Expires/Extension ... BOS Review") are printed on 11x17 and name real
# projects, streets and "land development", but they are lists, not drawings.
STATUS_TABLE = re.compile(r"plans in process|project tracking updated|app(?:lication)?\.? ?no\.?.{0,120}?expir\w+/extension", re.I | re.S)


# Consultant reports and forms printed on 11x17 (campus master plans, park plans, "Complete Streets" checklists,
# ordinance text): paragraphs of prose with no title block and none of the notes a plan set's text sheets carry.
TITLE_BLOCK = re.compile(r"\bscale\b|\bnorth\b|sheet\s*(no\.?\s*)?\d|\blegend\b|drawn by|checked by|\bdwg\b", re.I)
PLAN_TEXT = re.compile(r"notes?\b|sequence|specification|\bpart \d|engineer|surveyor|tax parcel|deed|\bbmp|erosion|"
                       r"stormwater|planting|seeding|\binv\.|elev", re.I)


def is_report_page(text):
    words = len(text.split())
    sentences = len(re.findall(r"[a-z]{3,}[.] +[A-Z][a-z]", text))
    return sentences >= 4 and 200 <= words < 1000 and not TITLE_BLOCK.search(text) and not PLAN_TEXT.search(text)


def is_drawing(page):
    text = page.get_text()
    if STATUS_TABLE.search(text):
        return False, "status table"
    if is_report_page(text):
        return False, "report page"
    words = len(text.split())
    dollars = text.count("$")
    kw = sum(1 for rx in PLAN_WORDS if rx.search(text))
    if dollars >= 5 and kw < 4:
        return False, f"table ({dollars} $)"
    if kw >= 3:
        return True, f"{kw} drawing terms"
    if words < 40 and page.get_images():
        return True, "scanned drawing"
    return False, f"{kw} drawing terms, {words} words"


STRONG = re.compile(r"\bscale\b|\bnorth\b|\blegend\b|sheet\s*(no\.?\s*)?\d|site plan|sketch plan|land development|subdivision|"
                    r"lot line|record plan|concept(ual)? plan|layout plan|grading plan", re.I)


def is_reduced_plan(page):
    """A regular-size page (letter/legal) that is a plan shrunk down: packets and county reviews often include the
    plan this way. Either a CAD drawing (hundreds of drawn paths) or a picture covering most of the page, and in both
    cases plan words on the page (title block, scale, north arrow, legend)."""
    text = page.get_text()
    words = len(text.split())
    if text.count("$") >= 5:
        return False, "table ($)"
    if is_report_page(text):
        return False, "report page"
    kw = sum(1 for rx in PLAN_WORDS if rx.search(text))
    strong = len(set(m.group(0).lower() for m in STRONG.finditer(text)))
    if not strong:
        return False, f"no plan words ({kw})"
    area = page.rect.width * page.rect.height
    img_cover = 0.0
    for info in page.get_image_info():
        x0, y0, x1, y1 = info["bbox"]
        img_cover = max(img_cover, max(0, x1 - x0) * max(0, y1 - y0) / area)
    try:
        paths = len(page.get_drawings())
    except Exception:
        paths = 0
    if re.search(r"\bdear\s+(mr|ms|mrs|dr|sir|madam|members|board)\b|\bsincerely\b|\bregards\b|\brespectfully submitted\b", text, re.I):
        return False, "letter"
    if paths >= 2000 and kw >= 3 and words < 1500:
        return True, f"CAD drawing ({paths} paths, {kw} terms)"
    return False, f"{paths} paths, image {img_cover:.0%}, {kw} terms, {words} words"


def image_pdf(body):
    """A PNG/JPEG site plan as a one-page PDF sized in pixels (so a full-size sheet reads as one); anything else unchanged.
    Pictures under 2000 px on the long side are photos, renderings or thumbnails, not plan sheets."""
    if not (body[:3] == b"\xff\xd8\xff" or body[:8] == b"\x89PNG\r\n\x1a\n"):
        return body
    import pymupdf as fitz
    from PIL import Image
    img = Image.open(io.BytesIO(body))
    if max(img.size) < 2000:
        return body
    img.thumbnail((5000, 5000))
    buf = io.BytesIO(); img.convert("RGB").save(buf, "JPEG", quality=85)
    doc = fitz.open()
    page = doc.new_page(width=img.size[0], height=img.size[1])
    page.insert_image(page.rect, stream=buf.getvalue())
    return doc.tobytes()


def sheets_of(pdf_bytes):
    import pymupdf as fitz
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    found = []
    for i, page in enumerate(doc):
        w, h = page.rect.width, page.rect.height
        ok, why = is_drawing(page) if max(w, h) >= MIN_LONG_SIDE else is_reduced_plan(page)
        if os.environ.get("PLAN_DEBUG"):
            print(f"    p{i + 1} {round(w)}x{round(h)} {'KEEP' if ok else 'skip'}: {why}")
        if ok:
            found.append((i, w, h) + rank(page) + (page.get_text()[:6000],))
    best = sorted(found, key=lambda f: (-f[3], f[0]))[:MAX_SHEETS]
    out = []
    for i, w, h, score, label, text in sorted(best, key=lambda f: f[0]):
        page = doc[i]
        zoom = min(WIDTH_PX / max(w, h), 2.5)
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        out.append((i + 1, w, h, pix.tobytes("jpeg", jpg_quality=72), score, label, text))
    return len(doc), len(found), out


# ---------- which project does a sheet belong to? ----------
# A packet often covers several projects, so a sheet is attached only to the project its title block names:
# the project's street address, distinctive words of its name/applicant/owner, or its parcel number.
GENERIC = set("""plan plans site sketch land development subdivision preliminary final record review township borough city
county pennsylvania street road avenue drive lane pike highway route north south east west lot lots parcel parcels
proposed existing amendment text zoning hearing board planning commission conditional special exception variance
appeal request application project property properties building buildings phase llc inc company associates partners
group holdings estate real the and for with from residential commercial industrial mixed use center plaza park
village crossing square place court ridge creek farm farms hill hills new old upper lower main construction data
improvements improvement landscaping green great memorial heritage renovation renovations addition expansion store
stores office offices center centre services service
engineering engineers engineer design designs designed revised revision consulting consultants surveying surveyors
infrastructure state first facility facilities storm stormwater surface agreement""".split())   # words every title block carries (engineering firm, "State Route", revisions)


def _words(*vals):
    out = set()
    for v in vals:
        for w in re.findall(r"[a-z][a-z'\-]{3,}", (v or "").lower()):
            w = w.strip("'-")
            if len(w) >= 4 and w not in GENERIC:
                out.add(w)
    return out


def match_score(text, proj):
    import addr
    t = (text or "").lower()
    if not t.strip():
        return 0, ""
    score, why = 0, []
    for a in addr.parse(proj["address"] or "")[:3]:
        num, name = a[0], a[2]
        if num and name and re.search(rf"\b{re.escape(str(num))}\b", t) and re.search(rf"\b{re.escape(name)}\b", t):
            score += 6; why.append("address"); break
    par = re.sub(r"\D", "", proj["parcel"] or "")
    if len(par) >= 6 and par in re.sub(r"\D", "", t):
        score += 4; why.append("parcel")
    flat = " ".join(re.findall(r"[a-z0-9]+", t))
    for field, pts in (("name", 5), ("applicant", 4), ("owner", 4)):
        phrase = " ".join(re.findall(r"[a-z0-9]+", re.sub(r"\(.*?\)|\b(llc|inc|lp|l\.p|corp|co)\b\.?", " ", (proj[field] or "").lower())))
        if len(phrase) >= 10 and len(phrase.split()) >= 2 and f" {phrase} " in f" {flat} ":
            score += pts; why.append(f"{field} on sheet"); break
    hits = [w for w in _words(proj["name"], proj["applicant"], proj["owner"]) if re.search(rf"\b{re.escape(w)}\b", t)]
    if hits:
        score += min(len(hits), 3) * 1.5; why.append("name: " + ", ".join(sorted(hits)[:3]))   # name words alone need 3
    return score, "; ".join(why)


STREET_TYPE = r"(?:road|rd|street|st|avenue|ave|drive|dr|lane|ln|pike|boulevard|blvd|court|ct|circle|way|place|pl|highway|hwy|parkway|pkwy)"


def street_on_sheet(text, address):
    """The name of the project's street if the sheet labels that street ('WESTON WAY'), else None."""
    t = " ".join((text or "").lower().split())
    for m in re.finditer(r"((?:[A-Za-z][A-Za-z'.]+\s+){1,3}?)" + STREET_TYPE + r"\b", address or "", re.I):
        name = " ".join(m.group(1).lower().split())
        if name and re.search(rf"\b{re.escape(name)}\s+{STREET_TYPE}\b", t):
            return name
    return None


def between(rows, taken):
    """Sheets that name no project but sit inside one project's plan set: consecutive pages of the same sheet size with
    the same project named on the sheet before and the sheet after. rows: (page, w, h, ...) of one document."""
    rows = sorted(rows, key=lambda r: r[0])
    out, i = [], 0
    while i < len(rows):
        if rows[i][0] in taken:
            i += 1; continue
        j = i
        while j < len(rows) and rows[j][0] not in taken:
            j += 1
        if 0 < i and j < len(rows):
            a, b, run = rows[i - 1], rows[j], rows[i:j]
            size = lambda r: (round(r[1] or 0), round(r[2] or 0))
            if taken[a[0]] == taken[b[0]] and b[0] - a[0] == len(run) + 1 and {size(r) for r in run} | {size(b)} == {size(a)}:
                out += [(r, taken[a[0]]) for r in run]
        i = j
    return out


# Ordinances, policies and studies have no plan set of their own: sheets in the same packet belong to other items.
NOT_A_SITE = re.compile(r"\bordinance|\bresolution\b|text amendment|\bamendments\b|\bchapter \d|comprehensive plan|\bbudget\b|capital improvement|\bopen space(,? and [a-z ]+)? plan\b|recreation plan|parks for all", re.I)


def assign(conn):
    """Rebuild plan_links: each sheet -> the one project it names. Runs after every plan run and pipeline rebuild."""
    sheets, sizes = [], {}
    for d, pg, path, score, label, text, w, h in conn.execute("select document_id, page, path, score, label, text, w, h from plan_sheets").fetchall():
        if STATUS_TABLE.search(text or ""):
            continue
        sheets.append((d, pg, path, score, label, text)); sizes[(d, pg)] = (w, h)
    docs = sorted({s[0] for s in sheets})
    projs = {}
    for i in range(0, len(docs), 200):
        for pid, name, address, applicant, owner, parcel, doc in conn.execute("""
              select p.id::text, p.name, p.address, p.applicant, p.owner, p.parcel, t->>'document_id'
                from pipeline p, jsonb_array_elements(p.timeline) t where t->>'document_id' = any(%s)""", (docs[i:i + 200],)).fetchall():
            if not (address or "").strip() and not (parcel or "").strip() and NOT_A_SITE.search(name or ""):
                continue
            projs.setdefault(doc, {})[pid] = dict(name=name, address=address, applicant=applicant, owner=owner, parcel=parcel)
    links = []
    # files a town posts as "the plans" of one current project: every drawing in them is that project's
    posts = {r[0] for r in conn.execute("""select id from documents where id = any(%s) and (meta->>'plan_post' = 'true'
              or source_page ~* 'Plans-Under-Review|active_plans|approved_plans|currentpcprojects|Land-Developments$')""", (docs,)).fetchall()}
    for doc, page, path, score, label, text in sheets:
        cands = projs.get(doc, {})
        if not cands:
            continue
        if doc in posts and len(cands) == 1:
            links.append((next(iter(cands)), doc, page, path, score, label, "posted by the town as this project's plans")); continue
        scored = sorted(((match_score(text, p), pid) for pid, p in cands.items()), key=lambda x: -x[0][0])
        (best, why), pid = scored[0]
        second = scored[1][0][0] if len(scored) > 1 else -1
        if best >= 4 and best > second:
            links.append((pid, doc, page, path, score, label, why))
        elif len(cands) == 1 and (cands[pid]["address"] or "").strip() and not (text or "").strip():
            links.append((pid, doc, page, path, score, label, "only project in this document (scanned sheet)"))
        elif len(cands) == 1 and sum(1 for rx in PLAN_WORDS if rx.search(text or "")) >= 3 \
                and not re.search(r"\bphotos?\b|photograph", text or "", re.I):
            street = street_on_sheet(text, cands[pid]["address"])
            if street:   # layout sheets often label only the streets; the title is on the cover sheet
                links.append((pid, doc, page, path, score, label, f"only project in this document; street: {street}"))
    taken, by_doc = {}, {}
    for l in links:
        taken.setdefault(l[1], {})[l[2]] = l[0]
    for doc, page, path, score, label, _ in sheets:
        if doc in taken:
            by_doc.setdefault(doc, []).append((page, *sizes[(doc, page)], path, score, label))
    n_named = len(links)
    for doc, rows in by_doc.items():
        for (page, _, _, path, score, label), pid in between(rows, taken[doc]):
            links.append((pid, doc, page, path, score, label, "inside this project's plan set"))
    print(f"plan matching: {len(links) - n_named} more sheets sit inside a matched plan set")
    with conn.transaction():
        conn.execute("delete from plan_links")
        with conn.cursor() as cur:
            cur.executemany("insert into plan_links (project_id, document_id, page, path, score, label, how) values (%s,%s,%s,%s,%s,%s,%s) on conflict do nothing", links)
    conn.commit()
    n_proj = len({l[0] for l in links})
    print(f"plan matching: {len(links)} of {len(sheets)} sheets matched to {n_proj} projects; the rest stay hidden")


# ---------- reading scanned sheets ----------
# Many packets carry plans as scans (or flattened drawings) with little or no readable text, so the title block can't
# name the project. Those sheets are read with Tesseract OCR once (plan_sheets.ocr), the text is added to the sheet,
# and the matching above then works the same way. Tested Dec 20, 2026: 11 of 14 unmatched packets matched afterwards.
OCR_SQL = """
with named as (select distinct t->>'document_id' as d from pipeline p, jsonb_array_elements(p.timeline) t),
     linked as (select document_id, page from plan_links)
select s.document_id, array_agg(s.page order by s.page), min(d.url),
       bool_or(exists (select 1 from linked l where l.document_id = s.document_id)) as has_link
  from plan_sheets s join documents d on d.id = s.document_id join named n on n.d = s.document_id
 where not coalesce(s.ocr, false) and length(coalesce(s.text, '')) < 200
   and not exists (select 1 from linked l where l.document_id = s.document_id and l.page = s.page)
 group by s.document_id
 order by 4, max(s.created_at) desc
 limit 300"""


OCR_WORKERS = 4
os.environ.setdefault("OMP_THREAD_LIMIT", "1")   # one core per Tesseract; pages run side by side instead


def render_for_ocr(page):
    import pymupdf as fitz
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    zoom = min(4500 / max(page.rect.width, page.rect.height), 200 / 72)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False, colorspace=fitz.csGRAY)
    return Image.frombytes("L", (pix.width, pix.height), pix.samples)


def read_image(img):
    import pytesseract
    try:
        return pytesseract.image_to_string(img, config="--psm 11", timeout=90)
    except Exception as ex:
        print(f"  OCR page: {str(ex)[:80]}"); return ""
    finally:
        img.close()


def ocr_pass(conn):
    """Read text-poor sheets of packets that name projects, until the time box runs out. Returns sheets read."""
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
    except Exception as ex:
        print(f"OCR skipped (Tesseract not available: {str(ex)[:80]})"); return 0
    import pymupdf as fitz
    from concurrent.futures import ThreadPoolExecutor
    pool = ThreadPoolExecutor(OCR_WORKERS)
    todo = conn.execute(OCR_SQL).fetchall()
    print(f"OCR: {len(todo)} packets have scanned sheets to read", flush=True)
    done = 0
    for doc_id, pages, url, _ in todo:
        if time.time() > DEADLINE - 120:
            print("OCR: time box reached; the rest continue next run"); break
        texts, unreadable = {}, True
        try:
            if allowed(url):
                r = requests.get(url, timeout=90, headers={"User-Agent": UA})
                body = image_pdf(r.content) if r.ok else b""
                if body.startswith(b"%PDF"):
                    unreadable = False
                    pdf = fitz.open(stream=body, filetype="pdf")
                    pages = [p for p in pages if p <= len(pdf)]
                    for i in range(0, len(pages), OCR_WORKERS):   # render one batch (PyMuPDF: one thread), read it in parallel
                        if time.time() > DEADLINE - 60:
                            break
                        batch = pages[i:i + OCR_WORKERS]
                        imgs = [render_for_ocr(pdf[p - 1]) for p in batch]
                        texts.update(zip(batch, pool.map(read_image, imgs)))
            if unreadable:   # file gone or blocked: mark read so it isn't fetched every night
                texts = {p: "" for p in pages}
            with conn.transaction():
                for p, t in texts.items():
                    conn.execute("update plan_sheets set text = left(coalesce(text, '') || %s, 8000), ocr = true where document_id = %s and page = %s",
                                 ("\n" + t.replace("\x00", ""), doc_id, p))
            conn.commit()
            done += len(texts)
        except Exception as ex:
            if isinstance(ex, psycopg.Error):
                conn.rollback()
            print(f"  OCR {doc_id}: {str(ex)[:120]}")
    print(f"OCR: read {done} sheets", flush=True)
    return done


def reset(conn):
    paths = [r[0] for r in conn.execute("select path from plan_sheets").fetchall()]
    h = {"Authorization": f"Bearer {SB_KEY}", "apikey": SB_KEY}
    for i in range(0, len(paths), 100):
        requests.delete(f"{SB_URL}/storage/v1/object/{BUCKET}", headers=h, json={"prefixes": paths[i:i + 100]}, timeout=60)
    conn.execute("delete from plan_sheets"); conn.execute("delete from plan_docs"); conn.execute("delete from plan_links"); conn.commit()
    print(f"reset: removed {len(paths)} previews")


BUSY = (psycopg.errors.DeadlockDetected, psycopg.errors.LockNotAvailable, psycopg.errors.SerializationFailure)


def main():
    if not (SB_URL and SB_KEY):
        raise SystemExit("SUPABASE_URL / SUPABASE_SERVICE_KEY missing")
    conn = connect()
    run_ddl(conn, SETUP)
    ensure_bucket()
    if os.environ.get("PLAN_RESET") == "yes":
        reset(conn)
    if "--assign-only" in sys.argv:
        assign(conn); return
    todo = conn.execute(CANDIDATES, (DETECTOR, MAX_DOCS)).fetchall()
    print(f"{len(todo)} PDFs to check this run")
    stats = {"checked": 0, "with_plans": 0, "sheets": 0, "skipped": 0, "errors": 0}
    last_host = {}
    for doc_id, url, linked in todo:
        if time.time() > DEADLINE:
            print("time box reached; the rest continue next run"); break
        status, pages, n, note = "ok", None, 0, None
        try:
            if not allowed(url):
                status = "robots"
            else:
                host = urlparse(url).netloc
                wait = 2 - (time.time() - last_host.get(host, 0))
                if wait > 0:
                    time.sleep(wait)
                r = requests.get(url, timeout=90, headers={"User-Agent": UA}, stream=True)
                last_host[host] = time.time()
                body = r.raw.read(MAX_MB * 1_000_000 + 1, decode_content=True) if r.ok else b""
                if not r.ok:
                    status = f"http {r.status_code}"
                elif len(body) > MAX_MB * 1_000_000:
                    status, note = "too big", f">{MAX_MB} MB"
                if status == "ok" and not body.startswith(b"%PDF"):
                    body = image_pdf(body)   # a site plan posted as a picture becomes a one-sheet PDF
                if status != "ok":
                    pass
                elif not body.startswith(b"%PDF"):
                    status = "not pdf"
                else:
                    pages, total, imgs = sheets_of(body)
                    old = [x for (x,) in conn.execute("select path from plan_sheets where document_id = %s", (doc_id,)).fetchall()]
                    conn.execute("delete from plan_sheets where document_id = %s", (doc_id,))
                    if old:
                        requests.delete(f"{SB_URL}/storage/v1/object/{BUCKET}", json={"prefixes": old}, timeout=60,
                                        headers={"Authorization": f"Bearer {SB_KEY}", "apikey": SB_KEY})
                    for pno, w, h, jpg, score, label, text in imgs:
                        path = f"{safe(doc_id)}/p{pno}.jpg"
                        upload(path, jpg)
                        conn.execute("""insert into plan_sheets (document_id, page, w, h, path, score, label, text) values (%s,%s,%s,%s,%s,%s,%s,%s)
                                        on conflict (document_id, page) do update set path = excluded.path, w = excluded.w,
                                          h = excluded.h, score = excluded.score, label = excluded.label, text = excluded.text, ocr = false""",
                                     (doc_id, pno, w, h, path, score, label, (text or "").replace("\x00", "")))
                    n = len(imgs)
                    note = f"{total} drawing pages" if total else None
        except Exception as ex:
            if isinstance(ex, psycopg.Error):
                conn.rollback()   # a lock clash with another job (e.g. a deadlock) aborts the transaction
                if isinstance(ex, BUSY):
                    print(f"  db busy on {doc_id}; it will be re-checked next run", flush=True)
                    time.sleep(5); continue
            status, note, n = "error", str(ex)[:200], 0
            stats["errors"] += 1
        try:
            conn.execute("""insert into plan_docs (document_id, status, pages, sheets, note, detector) values (%s,%s,%s,%s,%s,%s)
                            on conflict (document_id) do update set checked_at = now(), status = excluded.status,
                              pages = excluded.pages, sheets = excluded.sheets, note = excluded.note, detector = excluded.detector""",
                         (doc_id, status, pages, n, note, DETECTOR))
            conn.commit()
        except BUSY:
            conn.rollback()
            print(f"  db busy on {doc_id}; it will be re-checked next run", flush=True)
            time.sleep(5); continue
        stats["checked"] += 1
        if status != "ok":
            stats["skipped"] += 1
        if n:
            stats["with_plans"] += 1; stats["sheets"] += n
            print(f"  plans: {doc_id} ({n} sheets{', project' if linked else ''})", flush=True)
    left = conn.execute("""select count(*) from documents d where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.meta->>'plan_post' = 'true' or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)')
                             and coalesce(d.kind,'') <> 'minutes' and d.url like 'http%%'
                             and not exists (select 1 from plan_docs x where x.document_id = d.id and coalesce(x.detector, 1) >= %s and coalesce(x.note, '') <> '>120 MB'
                     and not (x.sheets = 30 and x.note ~ '^(3[1-9]|[4-9][0-9]|[0-9]{3,}) '))""",
                          (DETECTOR,)).fetchone()[0]
    if "--no-ocr" not in sys.argv:
        ocr_pass(conn)
    for attempt in range(3):   # the full rebuild can clash with another job's lock; retry briefly
        try:
            assign(conn); break
        except BUSY:
            conn.rollback(); print("plan matching: db busy, retrying", flush=True); time.sleep(30)
    print(f"checked {stats['checked']} PDFs: {stats['with_plans']} had plan sheets ({stats['sheets']} previews saved); "
          f"{stats['skipped']} skipped (robots/blocked/not PDF), {stats['errors']} errors; {left} PDFs left to check")


if __name__ == "__main__":
    main()
