"""
Dry run for a staged state: does each town actually post usable records? Nothing is saved to the database,
nothing goes to the AI, and no documents are stored; only a per-town summary (registry/out/states/<st>_dryrun.csv).

For each town found by the state survey (registry/out/states/<st>_detected.json):
  - read its agenda/meeting pages the same way the Pennsylvania collectors do (CivicPlus Agenda Center, or the
    town's own document pages: the survey's documents, planning and zoning pages),
  - count dated documents in the last 6 and 12 months, the newest date, and which boards post,
  - download up to SAMPLE recent planning/zoning documents and count plan sheets with the plan detector
    (page size and drawing checks; free, no AI).
Respects robots.txt and pauses between requests to the same site (PoliteSession), like every collector.

  SHARD=0/10 python tools/state_dryrun.py nj
"""
import csv, json, os, re, sys, time
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "collectors"))
sys.path.insert(0, HERE)
from civicplus import PoliteSession, parse_agenda_center, KEEP_BOARD, SKIP_BOARD
import pagewatch

SAMPLE = int(os.environ.get("SAMPLE", "2"))
MAX_PDF = 60 * 1024 * 1024
DEV = re.compile(r"planning|zoning|land use|land development|subdivision|site plan|adjustment", re.I)
TODAY = date.today()
D6, D12 = (TODAY - timedelta(days=183)).isoformat(), (TODAY - timedelta(days=365)).isoformat()


def plan_pages(pdf):
    """Pages the plan detector keeps (oversized drawings or shrunk-down CAD plans)."""
    import pymupdf as fitz
    from plan_sheets import is_drawing, is_reduced_plan, MIN_LONG_SIDE
    doc = fitz.open(stream=pdf, filetype="pdf")
    n = 0
    for page in doc:
        w, h = page.rect.width, page.rect.height
        ok, _ = is_drawing(page) if max(w, h) >= MIN_LONG_SIDE else is_reduced_plan(page)
        n += bool(ok)
    return len(doc), n


def run(d):
    out = {"key": d["key"], "name": d["name"], "county": d["county"], "type": d["type"], "population": d.get("population", ""),
           "website": d.get("final_url") or "", "route": "", "pages_read": 0, "docs": 0, "docs_12mo": 0, "docs_6mo": 0,
           "newest": "", "dev_boards": "", "dev_docs_12mo": 0, "sampled": 0, "sample_pages": 0, "plan_sheets": 0,
           "error": ""}
    if not d.get("reachable"):
        out["route"] = "blocked" if d.get("blocked") else "unreachable"
        return out
    vendors = [k for k in (d.get("vendors") or {}) if k != "YouTube (video)"]
    docs, seen = [], set()
    try:
        base = d["final_url"]
        sess = PoliteSession(f"{urlparse(base).scheme}://{urlparse(base).netloc}")
        if d["key"] in AUTO:   # meeting pages chosen by the same page-finding step Pennsylvania's towns went through
            out["route"] = "page watcher"
            for u, board, opts in AUTO[d["key"]]:
                try:
                    r = sess.get(u); out["pages_read"] += 1
                except Exception as e:
                    out["error"] = str(e)[:120]; continue
                for x in pagewatch.find_docs(r.text, u, board, opts):
                    if x["url"] not in seen:
                        seen.add(x["url"]); docs.append(x)
        else:
            if d.get("agenda_center"):
                out["route"] = "CivicPlus"
                r = sess.get(d["agenda_center"]); out["pages_read"] += 1
                docs = [x for x in parse_agenda_center(r.text, base)]
                if not docs:   # an empty Agenda Center (no categories): the town posts elsewhere, so keep looking below
                    out["error"] = f"agenda center empty (HTTP {r.status_code})"
                    out["route"] = ""
        if out["route"] or docs:
            pass
        elif vendors:
            out["route"] = f"vendor: {vendors[0]}"   # needs that vendor's connector; not read in the dry run
            return out
        else:
            out["route"] = "no meeting pages found"
            pages = []
            if d.get("doc_page") and d["doc_page"].get("url"):
                pages.append(d["doc_page"]["url"])
            for k in ("agendas", "planning", "zoning", "minutes"):
                pages += (d.get("links") or {}).get(k, [])[:2]
            for u in list(dict.fromkeys(pages))[:5]:
                if urlparse(u).netloc != urlparse(base).netloc:
                    continue   # other hosts (vendor portals) need their own connector; counted as a route, not read here
                try:
                    r = sess.get(u); out["pages_read"] += 1
                except Exception as e:
                    out["error"] = str(e)[:120]; continue
                pb = "Planning Board" if re.search(r"planning", u, re.I) else ("Zoning Board" if re.search(r"zoning|adjustment", u, re.I) else None)
                for x in pagewatch.find_docs(r.text, u, pb, {"default": "Board"}):
                    if x["url"] not in seen:
                        seen.add(x["url"]); docs.append(x)
    except Exception as e:
        out["error"] = str(e)[:160]
        return out
    docs = [x for x in docs if not SKIP_BOARD.search(x.get("board") or "")]
    dated = [x for x in docs if x.get("meeting_date")]
    out["docs"] = len(dated)
    out["docs_12mo"] = sum(1 for x in dated if x["meeting_date"] >= D12)
    out["docs_6mo"] = sum(1 for x in dated if x["meeting_date"] >= D6)
    out["newest"] = max((x["meeting_date"] for x in dated), default="")
    dev = [x for x in dated if DEV.search((x.get("board") or "") + " " + (x.get("title") or ""))]
    out["dev_boards"] = "; ".join(sorted({x["board"] for x in dev if x.get("board")}))[:120]
    out["dev_docs_12mo"] = sum(1 for x in dev if x["meeting_date"] >= D12)
    # plan sample: newest planning/zoning agendas or packets (not minutes)
    pick = sorted([x for x in dev if x["meeting_date"] >= D12 and (x.get("kind") or "") != "minutes"],
                  key=lambda x: x["meeting_date"], reverse=True)[:SAMPLE]
    for x in pick:
        try:
            s2 = sess if urlparse(x["url"]).netloc == urlparse(base).netloc else PoliteSession(f"{urlparse(x['url']).scheme}://{urlparse(x['url']).netloc}")
            r = s2.get(x["url"])
            if r.status_code != 200 or not r.content[:5].startswith(b"%PDF") or len(r.content) > MAX_PDF:
                continue
            n, p = plan_pages(r.content)
            out["sampled"] += 1; out["sample_pages"] += n; out["plan_sheets"] += p
        except Exception as e:
            out["error"] = (out["error"] + " | sample: " + str(e)[:80]).strip(" |")
    return out


AUTO = {}

if __name__ == "__main__":
    st = sys.argv[1]
    ap = os.path.join(HERE, "..", "registry", "out", "states", f"{st}_auto_sites.json")
    if os.path.exists(ap):
        AUTO.update({t["key"]: t["pages"] for t in json.load(open(ap))})
    det = json.load(open(os.path.join(HERE, "..", "registry", "out", "states", f"{st}_detected.json")))
    det.sort(key=lambda d: d["key"])
    tag = st
    if os.environ.get("SHARD"):
        i, n = map(int, os.environ["SHARD"].split("/"))
        det = det[i::n]; tag = f"{st}_{i:02d}"
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:   # different sites in parallel; each site is paced
        rows = list(ex.map(run, det))
    path = os.path.join(HERE, "..", "registry", "out", "states", f"{tag}_dryrun.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    posting = sum(1 for r in rows if r["docs_12mo"])
    print(f"{st}: {len(rows)} towns, {posting} posted in the last 12 months, "
          f"{sum(1 for r in rows if r['plan_sheets'])} with plan sheets in the sample ({time.time() - t0:.0f}s)")
