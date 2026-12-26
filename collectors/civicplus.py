"""
ZoningTrack collector for municipalities on the CivicPlus "Agenda Center" platform.

For each configured municipality it:
  1. checks the site's robots.txt and honors its rules and crawl delay,
  2. reads the Agenda Center page and finds every agenda and minutes document,
  3. downloads new documents (within LOOKBACK_DAYS) and extracts their text,
  4. saves text to data/<muni>/text/<doc_id>.txt and a record to data/<muni>/documents.json.

It is incremental: documents already collected are skipped, so daily runs only fetch what's new.
"""
import hashlib, io, json, os, re, sys, time
from datetime import date, datetime, timedelta, timezone
from urllib import robotparser
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "190"))
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# Checked Dec 11 and 21, 2026: these CivicPlus sites have an empty Agenda Center (0 found every run) and post elsewhere:
#   catasauqua -> Diligent Community portal; pennsburg-montgomery, harmar-allegheny (since 2025) -> eCode360;
#   peters-washington, west-brandywine-chester, manheim-lancaster, swarthmore-delaware -> pagewatch.py;
#   marshall-allegheny -> Document Center folders, whose file lists load from /admin/..., which its robots.txt
#   disallows (not collected). upper-uwchlan-chester: Archive.aspx?AMID=56 holds only one 2021-23 project.
#   When a site moves to a portal, its Agendas & Minutes page names it: look for {"tenant": "..."} (civicclerk.py).
# Removed Dec 21, 2026: plum-venango and pine-armstrong pointed at the websites of Plum Borough and Pine Township in
#   Allegheny County (same name, other county), so Plum's projects showed up twice, once in the wrong county.
MUNICIPALITIES = [
    {"key": "forks", "name": "Forks Township", "county": "Northampton",
     "base": "https://www.forkstownship.org"},
    # Lehigh Valley (Nov 2026): their robots.txt turns away AI crawlers (GPTBot, ClaudeBot...) but not this collector
    {"key": "easton", "name": "City of Easton", "county": "Northampton", "base": "https://www.easton-pa.com"},
    {"key": "emmaus", "name": "Emmaus Borough", "county": "Lehigh", "base": "https://www.emmauspa.gov"},
    {"key": "catasauqua", "name": "Catasauqua Borough", "county": "Lehigh", "base": "https://www.catasauqua.org"},
    # Lower Macungie: lowermac.org stopped answering; the township's CivicPlus site is lowermac.com
    {"key": "lower-macungie", "name": "Lower Macungie Township", "county": "Lehigh", "base": "https://www.lowermac.com"},
    {"key": "slatington", "name": "Slatington Borough", "county": "Lehigh", "base": "https://www.slatington.org"},
    # Berks County (Nov 2026)
    {"key": "boyertown-berks", "name": "Boyertown Borough", "county": "Berks", "base": "https://www.boyertownborough.org"},
    {"key": "marion-berks", "name": "Marion Township", "county": "Berks", "base": "https://www.mariontwpberks.com"},
    # Muhlenberg (Berks) moved its agendas to CivicClerk: collected by civicclerk.py
    {"key": "south-heidelberg-berks", "name": "South Heidelberg Township", "county": "Berks", "base": "https://www.shtwp.org"},
    {"key": "womelsdorf-berks", "name": "Womelsdorf Borough", "county": "Berks", "base": "https://www.womelsdorfborough.org"},
    {"key": "wyomissing-berks", "name": "Wyomissing Borough", "county": "Berks", "base": "https://wyomissingboro.org"},
    # Montgomery, Bucks, York: largest towns on CivicPlus
    {"key": "lower-providence-montgomery", "name": "Lower Providence Township", "county": "Montgomery", "base": "https://www.lowerprovidence.org"},
    {"key": "limerick-montgomery", "name": "Limerick Township", "county": "Montgomery", "base": "https://www.limerickpa.org"},
    {"key": "whitpain-montgomery", "name": "Whitpain Township", "county": "Montgomery", "base": "https://www.whitpaintownship.org"},
    {"key": "lansdale-montgomery", "name": "Lansdale Borough", "county": "Montgomery", "base": "https://www.lansdale.org"},
    {"key": "pottstown-montgomery", "name": "Pottstown Borough", "county": "Montgomery", "base": "https://www.pottstown.org"},
    {"key": "bristol-bucks", "name": "Bristol Township", "county": "Bucks", "base": "https://www.bristoltwppa.gov"},
    {"key": "buckingham-bucks", "name": "Buckingham Township", "county": "Bucks", "base": "https://www.buckinghampa.org"},
    {"key": "hanover-york", "name": "Hanover Borough", "county": "York", "base": "https://hanoverboroughpa.gov"},
    # Statewide: towns on CivicPlus found by the statewide registry (98 towns, Dec 2026)
    {"key": "millcreek-erie", "name": "Millcreek Township", "county": "Erie", "base": "https://www.millcreektownship.com"},
    {"key": "lower-paxton-dauphin", "name": "Lower Paxton Township", "county": "Dauphin", "base": "https://www.lowerpaxton-pa.gov"},
    {"key": "hempfield-westmoreland", "name": "Hempfield Township", "county": "Westmoreland", "base": "https://www.hempfieldtwp.com"},
    {"key": "wilkes-barre-luzerne", "name": "City of Wilkes-Barre", "county": "Luzerne", "base": "https://www.wilkes-barre.city"},
    {"key": "north-huntingdon-westmoreland", "name": "North Huntingdon Township", "county": "Westmoreland", "base": "https://www.township.north-huntingdon.pa.us"},
    {"key": "shaler-allegheny", "name": "Shaler Township", "county": "Allegheny", "base": "https://www.shaler.org"},
    {"key": "mccandless-allegheny", "name": "McCandless Township", "county": "Allegheny", "base": "https://www.townofmccandless.org"},
    {"key": "monroeville-allegheny", "name": "Monroeville Borough", "county": "Allegheny", "base": "https://www.monroeville.pa.us"},
    {"key": "plum-allegheny", "name": "Plum Borough", "county": "Allegheny", "base": "https://www.plumboro.com"},
    {"key": "upper-moreland-montgomery", "name": "Upper Moreland Township", "county": "Montgomery", "base": "https://www.uppermoreland.org"},
    {"key": "marple-delaware", "name": "Marple Township", "county": "Delaware", "base": "https://www.marpletwp.com"},
    {"key": "west-goshen-chester", "name": "West Goshen Township", "county": "Chester", "base": "https://www.westgoshen.org"},
    # peters-washington moved to the page watcher (Plans Under Review page, Dec 2026): its Agenda Center is empty
    {"key": "west-mifflin-allegheny", "name": "West Mifflin Borough", "county": "Allegheny", "base": "https://www.westmifflin.gov"},
    {"key": "murrysville-westmoreland", "name": "Murrysville Borough", "county": "Westmoreland", "base": "https://www.murrysville.com"},
    {"key": "baldwin-allegheny", "name": "Baldwin Borough", "county": "Allegheny", "base": "https://www.baldwinborough.org"},
    {"key": "mckeesport-allegheny", "name": "City of McKeesport", "county": "Allegheny", "base": "https://mckeesport-pa.gov"},
    {"key": "hampton-allegheny", "name": "Hampton Township", "county": "Allegheny", "base": "https://www.hampton-pa.gov"},
    {"key": "west-whiteland-chester", "name": "West Whiteland Township", "county": "Chester", "base": "https://www.westwhiteland.org"},
    {"key": "uwchlan-chester", "name": "Uwchlan Township", "county": "Chester", "base": "https://www.uwchlan.com"},
    {"key": "warwick-lancaster", "name": "Warwick Township", "county": "Lancaster", "base": "https://www.warwicktownship.org"},
    {"key": "whitemarsh-montgomery", "name": "Whitemarsh Township", "county": "Montgomery", "base": "https://www.whitemarshtwp.org"},
    {"key": "hermitage-mercer", "name": "Hermitage city (comb.) Township", "county": "Mercer", "base": "https://www.hermitage.net"},
    {"key": "phoenixville-chester", "name": "Phoenixville Borough", "county": "Chester", "base": "https://www.phoenixville.org"},
    {"key": "middle-smithfield-monroe", "name": "Middle Smithfield Township", "county": "Monroe", "base": "https://www.middlesmithfieldtownship.com"},
    {"key": "upper-gwynedd-montgomery", "name": "Upper Gwynedd Township", "county": "Montgomery", "base": "https://www.uppergwynedd.org"},
    {"key": "west-norriton-montgomery", "name": "West Norriton Township", "county": "Montgomery", "base": "https://www.westnorritontwp.org"},
    {"key": "patton-centre", "name": "Patton Township", "county": "Centre", "base": "https://twp.patton.pa.us"},
    {"key": "west-lampeter-lancaster", "name": "West Lampeter Township", "county": "Lancaster", "base": "https://www.westlampeter.com"},
    {"key": "antrim-franklin", "name": "Antrim Township", "county": "Franklin", "base": "https://www.twp.antrim.pa.us"},
    {"key": "south-fayette-allegheny", "name": "South Fayette Township", "county": "Allegheny", "base": "https://southfayettepa.com"},
    {"key": "north-fayette-allegheny", "name": "North Fayette Township", "county": "Allegheny", "base": "https://www.northfayettepa.gov"},
    {"key": "franklin-park-allegheny", "name": "Franklin Park Borough", "county": "Allegheny", "base": "https://www.franklinparkborough.us"},
    {"key": "ephrata-lancaster", "name": "Ephrata Borough", "county": "Lancaster", "base": "https://ephrataboro.org"},
    {"key": "west-bradford-chester", "name": "West Bradford Township", "county": "Chester", "base": "https://www.westbradford.org"},
    {"key": "new-garden-chester", "name": "New Garden Township", "county": "Chester", "base": "https://www.newgarden.org"},
    {"key": "lower-burrell-westmoreland", "name": "City of Lower Burrell", "county": "Westmoreland", "base": "https://www.cityoflowerburrell.com"},
    {"key": "cecil-washington", "name": "Cecil Township", "county": "Washington", "base": "https://www.ceciltownship-pa.gov"},
    {"key": "elizabethtown-lancaster", "name": "Elizabethtown Borough", "county": "Lancaster", "base": "https://www.etownonline.com"},
    # Girard moved from a WordPress site to CivicPlus in Dec 2026; earlier meetings were already collected from the old pages
    {"key": "girard-erie", "name": "Girard Township", "county": "Erie", "base": "https://www.girardtownship.com", "since": "2026-12-10"},
    {"key": "upper-uwchlan-chester", "name": "Upper Uwchlan Township", "county": "Chester", "base": "https://www.upperuwchlan-pa.gov"},
    {"key": "north-middleton-cumberland", "name": "North Middleton Township", "county": "Cumberland", "base": "https://www.nmiddleton.com"},
    {"key": "lansdowne-delaware", "name": "Lansdowne Borough", "county": "Delaware", "base": "https://www.lansdowneborough.com"},
    {"key": "willistown-chester", "name": "Willistown Township", "county": "Chester", "base": "https://www.willistown.pa.us"},
    {"key": "upper-providence-delaware", "name": "Upper Providence Township", "county": "Delaware", "base": "https://www.upperprovidence.org"},
    {"key": "east-bradford-chester", "name": "East Bradford Township", "county": "Chester", "base": "https://www.eastbradford.org"},
    {"key": "west-hanover-dauphin", "name": "West Hanover Township", "county": "Dauphin", "base": "https://westhanover.com"},
    {"key": "college-centre", "name": "College Township", "county": "Centre", "base": "https://www.collegetownship.org"},
    {"key": "neshannock-lawrence", "name": "Neshannock Township", "county": "Lawrence", "base": "https://www.neshannock.org"},
    {"key": "swissvale-allegheny", "name": "Swissvale Borough", "county": "Allegheny", "base": "https://www.swissvaleborough.com"},
    {"key": "schuylkill-chester", "name": "Schuylkill Township", "county": "Chester", "base": "https://schuylkilltwp.org"},
    {"key": "west-earl-lancaster", "name": "West Earl Township", "county": "Lancaster", "base": "https://www.westearltwp.org"},
    {"key": "downingtown-chester", "name": "Downingtown Borough", "county": "Chester", "base": "https://www.downingtown.org"},
    {"key": "east-huntingdon-westmoreland", "name": "East Huntingdon Township", "county": "Westmoreland", "base": "https://www.easthuntingdontownship.org"},
    {"key": "kennett-chester", "name": "Kennett Township", "county": "Chester", "base": "https://www.kennett.pa.us"},
    {"key": "gettysburg-adams", "name": "Gettysburg Borough", "county": "Adams", "base": "https://www.gettysburgpa.gov"},
    {"key": "east-brandywine-chester", "name": "East Brandywine Township", "county": "Chester", "base": "https://www.ebrandywine.org"},
    {"key": "marshall-allegheny", "name": "Marshall Township", "county": "Allegheny", "base": "https://www.twp.marshall.pa.us"},
    {"key": "west-view-allegheny", "name": "West View Borough", "county": "Allegheny", "base": "https://www.wvboro.com"},
    {"key": "cumberland-greene", "name": "Cumberland Township", "county": "Greene", "base": "https://www.cmbtownship.com"},
    {"key": "sewickley-westmoreland", "name": "Sewickley Township", "county": "Westmoreland", "base": "https://www.sewickleytownship.org"},
    {"key": "east-hanover-dauphin", "name": "East Hanover Township", "county": "Dauphin", "base": "https://www.easthanovertwpdcpa.org"},
    {"key": "monaca-beaver", "name": "Monaca Borough", "county": "Beaver", "base": "https://www.monacapa.net"},
    {"key": "charlestown-chester", "name": "Charlestown Township", "county": "Chester", "base": "https://www.charlestowntwp.org"},
    {"key": "middlesex-butler", "name": "Middlesex Township", "county": "Butler", "base": "https://www.middlesextownship.org"},
    {"key": "media-delaware", "name": "Media Borough", "county": "Delaware", "base": "https://www.mediaborough.com"},
    {"key": "leacock-lancaster", "name": "Leacock Township", "county": "Lancaster", "base": "https://www.leacocktwp.com"},
    {"key": "findlay-allegheny", "name": "Findlay Township", "county": "Allegheny", "base": "https://www.findlay.pa.us"},
    {"key": "oxford-chester", "name": "Oxford Borough", "county": "Chester", "base": "https://www.oxfordboro.org"},
    {"key": "east-caln-chester", "name": "East Caln Township", "county": "Chester", "base": "https://www.eastcalntownship.gov"},
    {"key": "birmingham-chester", "name": "Birmingham Township", "county": "Chester", "base": "https://www.birminghamtownship.org"},
    {"key": "aldan-delaware", "name": "Aldan Borough", "county": "Delaware", "base": "https://www.aldanpa.gov"},
    {"key": "carroll-valley-adams", "name": "Carroll Valley Borough", "county": "Adams", "base": "https://www.carrollvalley.gov"},
    {"key": "pennsburg-montgomery", "name": "Pennsburg Borough", "county": "Montgomery", "base": "https://www.pennsburg.us"},
    {"key": "sewickley-allegheny", "name": "Sewickley Borough", "county": "Allegheny", "base": "https://www.sewickleyborough.org"},
    {"key": "millvale-allegheny", "name": "Millvale Borough", "county": "Allegheny", "base": "https://www.millvalepa.com"},
    {"key": "paradise-monroe", "name": "Paradise Township", "county": "Monroe", "base": "https://www.paradisetownship.com"},
    {"key": "malvern-chester", "name": "Malvern Borough", "county": "Chester", "base": "https://www.malvern.org"},
    {"key": "harmar-allegheny", "name": "Harmar Township", "county": "Allegheny", "base": "https://www.harmartownship-pa.gov"},
    {"key": "seven-fields-butler", "name": "Seven Fields Borough", "county": "Butler", "base": "https://www.sevenfields.org"},
    {"key": "bridgewater-susquehanna", "name": "Bridgewater Township", "county": "Susquehanna", "base": "https://www.bridgewatertwp.us"},
    {"key": "monaghan-york", "name": "Monaghan Township", "county": "York", "base": "https://www.monaghantownship.com"},
    {"key": "new-hope-bucks", "name": "New Hope Borough", "county": "Bucks", "base": "https://www.newhopeborough.org"},
    {"key": "red-hill-montgomery", "name": "Red Hill Borough", "county": "Montgomery", "base": "https://www.redhillborough.org"},
    {"key": "east-mckeesport-allegheny", "name": "East McKeesport Borough", "county": "Allegheny", "base": "https://www.eastmckeesportboro.com"},
    {"key": "blawnox-allegheny", "name": "Blawnox Borough", "county": "Allegheny", "base": "https://www.blawnox.com"},
    {"key": "bradford-woods-allegheny", "name": "Bradford Woods Borough", "county": "Allegheny", "base": "https://www.bradfordwoodspa.org"},
    # County planning commissions (statewide): only the planning board, projects filed under the town they're in
    {"key": "lancaster-county", "name": "Lancaster County Planning", "county": "Lancaster", "base": "https://lancastercountyplanning.org", "boards": r"^planning commission"},
    {"key": "cumberland-county", "name": "Cumberland County Planning", "county": "Cumberland", "base": "https://www.cumberlandcountypa.gov", "boards": r"^planning commission"},
    {"key": "luzerne-county", "name": "Luzerne County Planning", "county": "Luzerne", "base": "https://www.luzernecounty.org", "boards": r"^planning commission"},
    {"key": "centre-county", "name": "Centre County Planning", "county": "Centre", "base": "https://www.centrecountypa.gov", "boards": r"^planning commission"},
    {"key": "butler-county", "name": "Butler County Planning", "county": "Butler", "base": "https://www.butlercountypa.gov", "boards": r"^planning( commission)?$"},
    {"key": "clearfield-county", "name": "Clearfield County Planning", "county": "Clearfield", "base": "https://clearfieldcountypa.gov", "boards": r"planning"},
    {"key": "juniata-county", "name": "Juniata County Planning", "county": "Juniata", "base": "https://www.juniataco.org", "boards": r"planning"},
]
# Boards worth reading for development activity; parks, library, pension, police etc. are skipped
KEEP_BOARD = re.compile(r"planning|zoning|council|supervisors|commissioners|redevelop|historic|harb|land develop|subdivision|"
                        r"economic|municipal authority|board of trustees|hearing", re.I)
SKIP_BOARD = re.compile(r"park|recreation|library|shade tree|pension|police|fire|civil service|audit|emergency|ems\b|"
                        r"veteran|holiday|environmental advisory|tree|youth|senior|\barts?\b", re.I)


FOUND = {}  # source key -> documents found on its listing page this run (filled by every collector)


def year_archive_pages(html, page_url, years=None):
    """Some town sites, when they post next year's meeting schedule, move the year's minutes off the main page to a
    year page reached only from a drop-down menu ('council_minutes.html' -> '2026council_minutes.html'). Return the
    same-site addresses of this year's and last year's copies that the page links to (as links or menu options)."""
    from urllib.parse import urlparse
    years = years or [str(date.today().year), str(date.today().year - 1)]
    stem = page_url.split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1]
    name = os.path.splitext(stem)[0].lower()
    if not name:
        return []
    want = {f"{y}{sep}{name}" for y in years for sep in ("", "-", "_")} | {f"{name}{sep}{y}" for y in years for sep in ("", "-", "_")}
    host, out = urlparse(page_url).netloc, []
    for v in re.findall(r"""(?:value|href)\s*=\s*["']([^"'#<>\s]+)["']""", html, re.I):
        u = urljoin(page_url, v.strip())
        if urlparse(u).netloc != host:
            continue
        last = os.path.splitext(u.split("?")[0].rstrip("/").rsplit("/", 1)[-1])[0].lower()
        if last in want and u != page_url and u not in out:
            out.append(u)
    return out


def record_health(key, new=None, error=None):
    """Append this run's outcome for one source to data/<key>/health.json (last 90 runs) for the health check."""
    path = os.path.join(DATA_DIR, key, "health.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        hist = json.load(open(path))
    except Exception:
        hist = []
    hist.append(dict(run_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     status="error" if error else "ok", found=FOUND.get(key), new=new,
                     error=(str(error)[:300] if error else None)))
    json.dump(hist[-90:], open(path, "w"), indent=0)


class PoliteSession:
    """requests session that obeys robots.txt and waits between requests."""

    def __init__(self, base):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.rp = robotparser.RobotFileParser()
        robots_url = urljoin(base, "/robots.txt")
        r = None
        for i in range(3):
            try:
                r = self.s.get(robots_url, timeout=60); break
            except requests.RequestException:
                if i == 2: raise
                time.sleep(20 * (i + 1))
        if r.status_code in (401, 403):
            self.rp.parse(["User-agent: *", "Disallow: /"])   # rules file refused: stay out
        elif r.status_code >= 400 or "html" in r.headers.get("content-type", "").lower():
            self.rp.parse([])                                  # no rules file: no restrictions
        else:
            self.rp.parse(r.text.splitlines())
        self.delay = max(self.rp.crawl_delay(UA) or 0, 5)
        self.last = 0.0

    def _retry(self, url, tries=4):
        for i in range(tries):
            try:
                r = self.s.get(url, timeout=60)
                r.raise_for_status()
                return r
            except requests.RequestException:
                if i == tries - 1:
                    raise
                time.sleep(30 * (i + 1))

    def get(self, url):
        if not self.rp.can_fetch(UA, url):
            raise PermissionError(f"robots.txt disallows {url}")
        wait = self.last + self.delay - time.time()
        if wait > 0:
            time.sleep(wait)
        r = self._retry(url)
        self.last = time.time()
        return r


def parse_agenda_center(html, base):
    """Return one record per agenda/minutes document listed on an Agenda Center page."""
    soup = BeautifulSoup(html, "html.parser")
    # map category panels to their board names
    boards = {}
    for h2 in soup.select("h2[aria-controls^=category-panel-]"):
        boards[h2["aria-controls"].replace("category-panel-", "")] = h2.get_text(strip=True)

    docs = []
    for table in soup.select("table[id^=table]"):
        board = boards.get(table["id"].replace("table", ""))
        if not board:   # some sites' panels lack aria-controls: take the category heading just above the table
            h = table.find_previous("h2")
            board = h.get_text(" ", strip=True) if h else "Unknown"
        for row in table.select("tr.catAgendaRow"):
            strong = row.select_one("strong[aria-label]")
            m = re.search(r"for (.+)$", strong["aria-label"]) if strong else None
            try:
                meeting_date = datetime.strptime(m.group(1), "%B %d, %Y").date()
            except (AttributeError, ValueError):
                continue
            for kind, sel in (("agenda", "a[href*='/ViewFile/Agenda/']"),
                              ("minutes", "a[href*='/ViewFile/Minutes/']")):
                a = row.select_one(sel)
                if not a:
                    continue
                href = a["href"].split("?")[0]
                docs.append({
                    "doc_id": f"{kind}{href.rsplit('/', 1)[-1]}",
                    "board": board,
                    "kind": kind,
                    "title": a.get_text(" ", strip=True) if kind == "agenda" else f"{board} Minutes",
                    "meeting_date": meeting_date.isoformat(),
                    "url": urljoin(base, href),
                })
    return docs


def pdf_text(content):
    """Text of each page. Big engineering plan sets can trip pypdf ("maximum number of tokens per stream"); those
    pages (or the whole file) are read with PyMuPDF instead, so the plan set is kept rather than skipped."""
    texts = []
    try:
        for page in PdfReader(io.BytesIO(content)).pages:
            try:
                texts.append(page.extract_text() or "")
            except Exception:
                texts.append(None)
    except Exception:
        texts = None
    if texts is None or None in texts:
        try:
            try:
                import pymupdf as fitz
            except ImportError:
                import fitz
            doc = fitz.open(stream=content, filetype="pdf")
            mu = [pg.get_text() for pg in doc]
            texts = mu if texts is None or len(texts) != len(mu) else [t if t is not None else mu[i] for i, t in enumerate(texts)]
        except Exception:
            if texts is None:
                raise
            texts = [t or "" for t in texts]
    return "\n\n".join(texts), len(texts)


import threading
_OCR_LOCK = threading.Lock()   # one scanned document at a time per job: OCR is memory-heavy
OCR_MAX_PAGES = 150


def ocr_text(content, max_pages=OCR_MAX_PAGES, long_side=None):
    """Read text from a scanned PDF with Tesseract OCR (installed on the GitHub runner), one page at a time so a
    long scanned packet can't exhaust the runner's memory."""
    from pdf2image import convert_from_bytes, pdfinfo_from_bytes
    import pytesseract
    with _OCR_LOCK:
        try:
            n = int(pdfinfo_from_bytes(content).get("Pages", 0))
        except Exception:
            n = OCR_MAX_PAGES
        out = []
        for p in range(1, min(n, max_pages) + 1):
            imgs = convert_from_bytes(content, dpi=200, first_page=p, last_page=p, **({"size": (long_side, None)} if long_side else {}))
            for img in imgs:
                out.append(pytesseract.image_to_string(img)); img.close()
        return "\n\n".join(out)


def collect(muni):
    out_dir = os.path.join(DATA_DIR, muni["key"])
    text_dir = os.path.join(out_dir, "text")
    os.makedirs(text_dir, exist_ok=True)
    index_path = os.path.join(out_dir, "documents.json")
    index = json.load(open(index_path)) if os.path.exists(index_path) else {}

    sess = PoliteSession(muni["base"])
    listing = parse_agenda_center(sess.get(urljoin(muni["base"], "/AgendaCenter")).text, muni["base"])
    cutoff = date.today() - timedelta(days=LOOKBACK_DAYS)
    # new documents, plus earlier scanned documents that haven't been OCR'd yet
    if muni.get("boards"):   # county sites: only the named board(s)
        listing = [d for d in listing if re.search(muni["boards"], d["board"].strip(), re.I)]
    elif muni["key"] != "forks":   # Forks keeps its existing all-boards history
        listing = [d for d in listing if KEEP_BOARD.search(d["board"]) and not SKIP_BOARD.search(d["board"])]
    since = max(cutoff.isoformat(), muni.get("since", ""))   # "since": site moved; older meetings came from its old pages
    todo = [d for d in listing if d["meeting_date"] >= since
            and (d["doc_id"] not in index or (index[d["doc_id"]].get("needs_ocr") and not index[d["doc_id"]].get("ocr")))]
    FOUND[muni["key"]] = len(listing)
    print(f"[{muni['key']}] {len(listing)} listed, {len(todo)} new within {LOOKBACK_DAYS} days "
          f"(crawl delay {sess.delay}s)")

    for d in todo:
        rec = dict(d, municipality=muni["name"], county=muni["county"],
                   collected_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        try:
            r = sess.get(d["url"])
            text, pages = pdf_text(r.content)
            needs_ocr = len(text.strip()) < 50 * pages
            if needs_ocr:
                text = ocr_text(r.content)
            rec.update(pages=pages, chars=len(text.strip()), needs_ocr=needs_ocr, ocr=needs_ocr)
            open(os.path.join(text_dir, d["doc_id"] + ".txt"), "w").write(text)
        except Exception as e:  # keep going; record the failure so it can be retried
            print(f"  ! {d['doc_id']}: {e}")
            continue
        index[d["doc_id"]] = rec
        print(f"  + {d['meeting_date']} {d['board']} {d['kind']} ({rec['pages']}p, {rec['chars']} chars)")
        json.dump(index, open(index_path, "w"), indent=1, sort_keys=True)

    json.dump(index, open(index_path, "w"), indent=1, sort_keys=True)
    return len(todo)


def shard_of(items, key):
    """SHARD="i/N" (parallel collection jobs): this job takes every N-th town."""
    s = os.environ.get("SHARD")
    if not s:
        return items
    i, n = map(int, s.split("/"))
    return [x for x in items if int(hashlib.md5(key(x).encode()).hexdigest(), 16) % n == i]


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    only = sys.argv[1:]
    todo = shard_of([m for m in MUNICIPALITIES if not only or m["key"] in only], lambda m: m["key"])
    def run(m):
        try:
            record_health(m["key"], new=collect(m))
        except Exception as e:  # one township being down shouldn't stop the others
            print(f"[{m['key']}] SKIPPED: {e}")
            record_health(m["key"], error=e)
    with ThreadPoolExecutor(max_workers=4) as ex:   # different towns in parallel; each site stays paced
        list(ex.map(run, todo))
