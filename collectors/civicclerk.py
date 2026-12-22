"""
ZoningTrack collector for towns on CivicClerk (a meeting-management portal used by many PA municipalities).

Each town ("tenant") has a public read API at https://<tenant>.api.civicclerk.com/v1. This collector lists the
meetings inside the lookback window, keeps the boards that handle land use (planning, zoning, governing body),
downloads each published agenda / minutes / packet PDF, and stores text + metadata by content hash like the
other collectors. Robots-aware and paced (shared PoliteSession).
Output: data/<key>/documents.json and data/<key>/text/<doc_id>.txt
"""
import hashlib, json, os, re, sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from civicplus import PoliteSession, pdf_text, ocr_text, FOUND, record_health, KEEP_BOARD, SKIP_BOARD

LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "190"))
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# key: (name, county, tenant)
SITES = {
    "muhlenberg-berks": ("Muhlenberg Township", "Berks", "muhlenbergtwppa"),
    # state-college-centre moved to pagewatch.py (Dec 2026): its CivicClerk portal stopped listing meetings mid-2026
    "hampden-cumberland": ("Hampden Township", "Cumberland", "hampdentwppa"),
    "west-chester-chester": ("West Chester Borough", "Chester", "westchesterpa"),
    "fox-chapel-allegheny": ("Fox Chapel Borough", "Allegheny", "foxchapelpa"),
    # its own site's Agenda Center stopped in 2023; its Agendas & Minutes page now opens this portal (Dec 21, 2026)
    "south-middleton-cumberland": ("South Middleton Township", "Cumberland", "southmiddletontwppa"),
    # CivicPlus sites whose Agendas & Minutes page shows this portal in place of the old, empty Agenda Center
    "upper-darby-delaware": ("Upper Darby Township", "Delaware", "upperdarbypa"),
    "moon-allegheny": ("Moon Township", "Allegheny", "moontwppa"),
    "ferguson-centre": ("Ferguson Township", "Centre", "fergusontwppa"),
    "north-strabane-washington": ("North Strabane Township", "Washington", "northstrabanetownshippa"),
    "pine-allegheny": ("Pine Township", "Allegheny", "pinepa"),
    "richland-allegheny": ("Richland Township", "Allegheny", "richlandtwppa"),
    "easttown-chester": ("Easttown Township", "Chester", "easttowntwppa"),
    # Not collected before: their own sites link these portals for agendas (Dec 22, 2026)
    "abington-montgomery": ("Abington Township", "Montgomery", "abingtonpa"),
    "norristown-montgomery": ("Norristown Municipality", "Montgomery", "norristownpa"),
    "upper-providence-montgomery": ("Upper Providence Township", "Montgomery", "upperprovidencetwppa"),
}

GENERIC_BOARD = re.compile(r"^(general|governing body|advisory body|council (first|second|third|fourth) \w+)$", re.I)
DATE_TEXT = re.compile(r"\b(mon|tues|wednes|thurs|fri|satur|sun)day\b,?|\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}(st|nd|rd|th)?,?(\s+20\d\d)?|\d{1,2}/\d{1,2}/\d{2,4}|\(?\d{1,2}:\d\d\s*[ap]\.?m\.?\)?", re.I)


def meeting_board(event):
    """'November 23, 2026 Planning Commission Regular Meeting' -> 'Planning Commission'"""
    t = DATE_TEXT.sub(" ", event)
    t = re.sub(r"\b(regular|special|rescheduled|workshop|work session|meeting|public hearing)\b.*$", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" -–(),")
    return re.sub(r"\s+Board$", "", t)


FILE_KINDS = re.compile(r"agenda|minutes|packet", re.I)


def kind_of(ftype, fname):
    t = f"{ftype} {fname}".lower()
    if "minute" in t:
        return "minutes"
    if "packet" in t:
        return "packet"
    return "agenda"


def events(sess, api, cutoff):
    """Past meetings, newest first, back to the cutoff (follows the API's paging links)."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = (f"{api}/Events?$filter=startDateTime ge {cutoff.isoformat()}T00:00:00Z and startDateTime le {now}"
           f"&$orderby=startDateTime desc")
    while url:
        d = sess.get(url).json()
        for e in d.get("value", []):
            yield e
        url = d.get("@odata.nextLink")


def collect(key):
    name, county, tenant = SITES[key]
    api = f"https://{tenant}.api.civicclerk.com/v1"
    out_dir = os.path.join(DATA_DIR, key); text_dir = os.path.join(out_dir, "text")
    os.makedirs(text_dir, exist_ok=True)
    index_path = os.path.join(out_dir, "documents.json")
    index = json.load(open(index_path)) if os.path.exists(index_path) else {}
    seen_hash = {v["sha256"] for v in index.values()}
    seen_url = {v["url"] for v in index.values()}

    sess = PoliteSession(f"https://{tenant}.api.civicclerk.com")
    cutoff = date.today() - timedelta(days=LOOKBACK_DAYS)
    docs = []
    for e in events(sess, api, cutoff):
        board = (e.get("categoryName") or e.get("eventName") or "").strip()
        label = f"{board} {e.get('eventName') or ''}"
        if GENERIC_BOARD.search(board) and KEEP_BOARD.search(e.get("eventName") or ""):   # "Governing Body", "General": the meeting's own name says which board
            board = meeting_board(e["eventName"]) or board
        if not KEEP_BOARD.search(label) or SKIP_BOARD.search(label) or re.search(r"cancel", e.get("eventName") or "", re.I):
            continue
        meeting = (e.get("startDateTime") or "")[:10] or None
        for f in e.get("publishedFiles") or []:
            if not FILE_KINDS.search(f"{f.get('type')} {f.get('name')}"):
                continue
            url = f"{api}/Meetings/GetMeetingFileStream(fileId={f['fileId']},plainText=false)"
            docs.append(dict(url=url, text=f.get("name") or f.get("type"), board=re.sub(r"\s+Board$", "", board),
                             kind=kind_of(f.get("type") or "", f.get("name") or ""), meeting_date=meeting,
                             source_page=f"https://{tenant}.portal.civicclerk.com/event/{e['id']}/files"))
    todo = [d for d in docs if d["url"] not in seen_url]
    FOUND[key] = len(docs)
    print(f"[{key}] {len(docs)} meeting documents in range, checking {len(todo)}")
    added = 0
    for d in todo:
        try:
            content = sess.get(d["url"]).content
            if not content.startswith(b"%PDF"):
                raise ValueError("not a PDF")
        except Exception as ex:
            print(f"  [{key}] ! {d['text'][:40]}: {ex}"); continue
        sha = hashlib.sha256(content).hexdigest()
        if sha in seen_hash:
            continue
        text, n = pdf_text(content)
        needs_ocr = len(text.strip()) < 50 * n
        if needs_ocr:
            text = ocr_text(content)
        slug = re.sub(r"[^a-z]+", "-", d["board"].lower()).strip("-")
        doc_id = f"{d['kind']}_{slug}_{d['meeting_date'] or 'undated'}_{sha[:10]}"
        index[doc_id] = dict(d, municipality=name, county=county, sha256=sha, pages=n, chars=len(text.strip()),
                             ocr=needs_ocr, collected_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        open(os.path.join(text_dir, doc_id + ".txt"), "w").write(text)
        seen_hash.add(sha); added += 1
        print(f"  + {d['meeting_date']} {d['board']} {d['kind']} ({n}p{', OCR' if needs_ocr else ''})")
        json.dump(index, open(index_path, "w"), indent=1, sort_keys=True)
    json.dump(index, open(index_path, "w"), indent=1, sort_keys=True)
    return added


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    only = [k for k in sys.argv[1:] if k in SITES] if sys.argv[1:] else list(SITES)   # ignore other collectors' towns
    def run(k):
        try:
            n = collect(k); record_health(k, new=n); return k, n
        except Exception as ex:
            print(f"[{k}] SKIPPED: {ex}"); record_health(k, error=ex); return k, None
    with ThreadPoolExecutor(max_workers=5) as ex:
        print("SUMMARY", dict(ex.map(run, only)))
