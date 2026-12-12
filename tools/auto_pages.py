"""
Auto page-watcher: set up custom-site towns (WordPress, Wix, GoDaddy, ...) without hand-configuring each one.

  python tools/auto_pages.py discover <region>   # find each town's document pages -> registry/out/pages/<key>.json
       env TOP=400 (most populous 'Page watcher' towns), SHARD=i/N (parallel jobs)
  python tools/auto_pages.py build <region>      # choose the meeting pages -> registry/out/auto_sites_candidate.json

A page is kept when it lists at least MIN_RECENT dated documents from 2025 on and isn't a forms / permits /
newsletter / ordinance page. Each kept page gets a board (planning commission, zoning hearing board, governing body)
from its address, title and links. After review, the candidate file is copied to collectors/auto_sites.json, which
collectors/pagewatch.py loads alongside its hand-made entries.
"""
import time
import csv, glob, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import unquote, urlparse

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
OUT = os.path.join(os.path.dirname(__file__), "..", "registry", "out")
PAGES = os.path.join(OUT, "pages")
MIN_RECENT = 3
SINCE = date(2025, 1, 1)

NOT_MEETING_PAGE = re.compile(r"form|permit|application|newsletter|ordinance|code|budget|financ|audit|job|employ|bid|rfp|"
                              r"recycl|trash|parks?\b|recreation|library|police|fire|tax|utilit|sewer|water|calendar-of-events|authorit|land.bank|pension|"
                              r"civil.service|historic|environmental|shade.tree|emergency", re.I)


def norm(u):
    """Same page whether http/https, with or without www or a trailing slash."""
    u = urlparse(u)
    return (u.netloc.lower().removeprefix("www.") + u.path.rstrip("/") + ("?" + u.query if u.query else "")).lower()
BOARDS = [
    ("Zoning Hearing Board", re.compile(r"zoning.hearing|\bzhb\b|zoning.board", re.I)),
    ("Planning Commission", re.compile(r"planning|\bpc[-_ ]", re.I)),
    ("Borough Council", re.compile(r"council", re.I)),
    ("Board of Supervisors", re.compile(r"supervisor|\bbos\b", re.I)),
    ("Board of Commissioners", re.compile(r"commissioner|\bboc\b", re.I)),
]
HARD_SKIP = re.compile(r"authorit|land.bank|pension|library|recreation|historic", re.I)   # meetings, but not development
MEETINGISH = re.compile(r"agenda|minute|meeting|hearing|packet|session", re.I)


def pages_dir(region):
    """Pennsylvania keeps registry/out/pages; a staged state ('states/nj') gets registry/out/states/pages/nj."""
    if "/" in region:
        return os.path.join(OUT, os.path.dirname(region), "pages", os.path.basename(region))
    return PAGES


def towns(region):
    rows = list(csv.DictReader(open(os.path.join(OUT, f"{region}_registry.csv"))))
    rows = [r for r in rows if r["collection_route"].startswith("Page watcher")]
    rows.sort(key=lambda r: -int(r.get("population") or 0))
    return rows[: int(os.environ.get("TOP", "400"))]


def discover_all(region):
    from discover_pages import discover
    rows = towns(region)
    s = os.environ.get("SHARD")
    if s:
        i, n = map(int, s.split("/")); rows = rows[i::n]
    pdir = pages_dir(region)
    os.makedirs(pdir, exist_ok=True)
    done = {f[:-5] for f in os.listdir(pdir) if f.endswith(".json")}   # resumed from an earlier run's results
    if done:
        print(f"{len(done)} towns already discovered; skipping them")
        rows = [r for r in rows if r["key"] not in done]
    budget = float(os.environ.get("BUDGET_MINUTES", "0")) * 60
    start = time.monotonic()
    def one(r):
        if budget and time.monotonic() - start > budget:
            print(f"[{r['key']}] skipped: time budget used up"); return
        lines = []
        found = discover(r, log=lines.append)
        json.dump(dict(key=r["key"], name=r["name"], county=r["county"], population=r.get("population"),
                       website=r["website"], pages=found), open(os.path.join(pdir, r["key"] + ".json"), "w"))
        print(f"[{r['key']}] {len(found)} document pages")
    ex = ThreadPoolExecutor(max_workers=6)   # different sites in parallel; each site stays paced
    futs = [ex.submit(one, r) for r in rows]
    for f in futs:
        left = (budget + 15 * 60 - (time.monotonic() - start)) if budget else None
        try:
            f.result(timeout=max(left, 1) if left is not None else None)
        except TimeoutError:
            print("stopping: time budget used up; keeping what was saved"); sys.stdout.flush(); os._exit(0)
        except Exception as e:
            print(f"  ! {type(e).__name__}: {str(e)[:80]}")


def board_of(page):
    hay = " ".join([page["url"], page.get("title", "")] + [t + " " + unquote(h) for t, h in page["docs"][:40]])
    path_title = page["url"] + " " + page.get("title", "")
    for name, rx in BOARDS:            # the page's own address/title decides first
        if rx.search(path_title):
            return name
    counts = [(len(rx.findall(hay)), name) for name, rx in BOARDS]
    best = max(counts)
    return best[1] if best[0] >= 2 else "Township Meetings"


def build(region):
    from pagewatch import parse_date
    out, stats = [], dict(towns=0, with_pages=0, pages=0)
    for f in sorted(glob.glob(os.path.join(pages_dir(region), "*.json"))):
        t = json.load(open(f)); stats["towns"] += 1
        kept = []
        seen_pages = set()
        for p in t["pages"]:
            if urlparse(p["url"]).path.strip("/") == "" or norm(p["url"]) in seen_pages:
                continue                    # homepages and http/https copies of the same page
            seen_pages.add(norm(p["url"]))
            if HARD_SKIP.search(urlparse(p["url"]).path + " " + p.get("title", "")):
                continue
            if NOT_MEETING_PAGE.search(urlparse(p["url"]).path + " " + p.get("title", "")) and not MEETINGISH.search(p["url"]):
                continue
            recent = set()
            for text, href in p["docs"]:
                fname = unquote(urlparse(href).path.rsplit("/", 1)[-1])
                if NOT_MEETING_PAGE.search(f"{text} {fname}") and not MEETINGISH.search(f"{text} {fname}"):
                    continue
                d = parse_date(text, fname)
                if d and SINCE <= d <= date.today():
                    recent.add(norm(href))
            if len(recent) >= MIN_RECENT:
                kept.append((p, recent))
        # drop pages whose recent documents are all listed on a bigger page already kept
        kept.sort(key=lambda x: -len(x[1]))
        chosen, covered = [], set()
        for p, recent in kept:
            if recent <= covered:
                continue
            covered |= recent
            kind = "minutes" if re.search(r"minute", p["url"] + p.get("title", ""), re.I) else None
            opts = {"kind": kind} if kind else {}
            chosen.append([p["url"], board_of(p), opts])
            if len(chosen) >= 5:
                break
        if chosen:
            stats["with_pages"] += 1; stats["pages"] += len(chosen)
            out.append(dict(key=t["key"], name=t["name"], county=t["county"], population=t.get("population"), pages=chosen))
    # staged states never write Pennsylvania's candidate file
    dest = os.path.join(OUT, f"{region}_auto_sites.json") if "/" in region else os.path.join(OUT, "auto_sites_candidate.json")
    json.dump(out, open(dest, "w"), indent=1)
    print(f"{stats['towns']} towns scanned; {stats['with_pages']} have usable meeting pages ({stats['pages']} pages)")
    for t in out[:25]:
        print(f"  {t['name']}, {t['county']} ({t.get('population')}): " + "; ".join(f"{b} {u[:70]}" for u, b, _ in t["pages"]))


if __name__ == "__main__":
    {"discover": discover_all, "build": build}[sys.argv[1]](sys.argv[2] if len(sys.argv) > 2 else "pa")
