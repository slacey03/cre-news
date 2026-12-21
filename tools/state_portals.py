"""
Second look for a staged state's dry run: towns whose first pass found nothing in 12 months but whose agendas sit in a
CivicClerk portal (linked from the site, or shown inside its Agendas & Minutes page). Counts what the portal lists and
samples plan sheets the same way tools/state_dryrun.py does, and updates that town's row in <st>_dryrun.csv.
Nothing goes to the database or the AI. Respects robots.txt and pauses between requests (PoliteSession).

  python tools/state_portals.py nj va ny oh wv de
"""
import csv, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "collectors")); sys.path.insert(0, HERE)
from bs4 import BeautifulSoup
from civicplus import PoliteSession, KEEP_BOARD, SKIP_BOARD
from civicclerk import FILE_KINDS, kind_of
from state_dryrun import plan_pages, DEV, D6, D12, SAMPLE, MAX_PDF

STATES = os.path.join(HERE, "..", "registry", "out", "states")
TENANT = [re.compile(r"\b([a-z0-9-]+)\.(?:portal\.|api\.)?civicclerk\.com", re.I),
          re.compile(r"clerkEmbedProps\s*=\s*\{\s*[\"']?tenant[\"']?\s*:\s*[\"']([A-Za-z0-9]+)[\"']", re.I)]
NOT_TENANT = {"www", "boardportal", "v8", "api", "portal", "help", "support", "cdn", "id"}


def tenants(text):
    out = []
    for rx in TENANT:
        out += [t.lower() for t in rx.findall(text) if t.lower() not in NOT_TENANT]
    return list(dict.fromkeys(out))


def quick(base):
    s = PoliteSession(base)
    plain = s._retry
    s._retry = lambda url, tries=1: plain(url, 1)
    return s


def from_site(site):
    """The town's home page and up to three of its agenda pages: which portal do they show?"""
    u0 = urlparse(site); base = f"{u0.scheme}://{u0.netloc}"
    s = quick(base); r = s.get(site)
    found = tenants(r.text)
    if found:
        return found
    pages = []
    for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
        h = urljoin(r.url, a["href"].strip()).split("#")[0]
        if re.search(r"agenda|minutes|public meetings", a.get_text(" ", strip=True) + h, re.I) and "AgendaCenter" not in h \
                and urlparse(h).netloc == urlparse(r.url).netloc and not re.search(r"\.(pdf|docx?)$", h, re.I) and h not in pages:
            pages.append(h)
    for h in pages[:3]:
        try:
            found = tenants(s.get(h).text)
        except Exception:
            continue
        if found:
            return found
    return []


def count(row, tenant):
    api = f"https://{tenant}.api.civicclerk.com/v1"
    s = quick(f"https://{tenant}.api.civicclerk.com")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = f"{api}/Events?$filter=startDateTime ge {D12}T00:00:00Z and startDateTime le {now}&$orderby=startDateTime desc"
    docs = []
    while url:
        d = s.get(url).json()
        for e in d.get("value", []):
            board = (e.get("categoryName") or e.get("eventName") or "").strip(); label = f"{board} {e.get('eventName') or ''}"
            if not KEEP_BOARD.search(label) or SKIP_BOARD.search(label):
                continue
            for f in e.get("publishedFiles") or []:
                if FILE_KINDS.search(f"{f.get('type')} {f.get('name')}"):
                    docs.append(dict(date=(e.get("startDateTime") or "")[:10], board=board, label=label, kind=kind_of(f.get("type") or "", f.get("name") or ""),
                                     url=f"{api}/Meetings/GetMeetingFileStream(fileId={f['fileId']},plainText=false)"))
        url = d.get("@odata.nextLink")
    if not docs:
        return False
    dev = [d for d in docs if DEV.search(d["label"])]
    row.update(route="CivicClerk", docs=len(docs), docs_12mo=len(docs), docs_6mo=sum(d["date"] >= D6 for d in docs), newest=max(d["date"] for d in docs),
               dev_boards="; ".join(sorted({d["board"] for d in dev}))[:120], dev_docs_12mo=len(dev), error="", sampled=0, sample_pages=0, plan_sheets=0)
    for d in sorted([d for d in dev if d["kind"] != "minutes"], key=lambda d: (d["kind"] == "packet", d["date"]), reverse=True)[:SAMPLE]:
        try:
            r = s.get(d["url"])
            if r.content[:5].startswith(b"%PDF") and len(r.content) <= MAX_PDF:
                n, p = plan_pages(r.content)
                row["sampled"] += 1; row["sample_pages"] += n; row["plan_sheets"] += p
        except Exception as ex:
            row["error"] = "sample: " + str(ex)[:80]
    return True


def look(args):
    row, known = args
    try:
        for t in (tenants(known) or from_site(row["website"]))[:2]:
            if count(row, t):
                return f"  {row['name']} ({row['county']}): {row['docs_12mo']} documents, {row['dev_docs_12mo']} from development boards, {row['plan_sheets']} plan sheets sampled [{t}]"
    except Exception as ex:
        return None if "robots" not in str(ex) else f"  {row['name']}: {str(ex)[:100]}"


if __name__ == "__main__":
    for st in sys.argv[1:]:
        path = os.path.join(STATES, f"{st}_dryrun.csv")
        rows = list(csv.DictReader(open(path)))
        soft = {r["key"]: r["agenda_software"] for r in csv.DictReader(open(os.path.join(STATES, f"{st}_registry.csv")))}
        todo = [(r, soft.get(r["key"], "")) for r in rows if not int(r["docs_12mo"] or 0) and r["website"] and r["route"] not in ("blocked", "unreachable")]
        before = sum(int(r["docs_12mo"] or 0) > 0 for r in rows)
        with ThreadPoolExecutor(24) as ex:
            for line in ex.map(look, todo):
                if line: print(line, flush=True)
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        print(f"{st}: looked at {len(todo)} towns; posting in 12 months {before} -> {sum(int(r['docs_12mo'] or 0) > 0 for r in rows)}; "
              f"development boards {sum(int(r['dev_docs_12mo'] or 0) > 0 for r in rows)}; with plan sheets {sum(int(r['plan_sheets'] or 0) > 0 for r in rows)}", flush=True)
