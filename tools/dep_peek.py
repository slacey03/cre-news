import sys, io, re, time, random, json, urllib.robotparser
from urllib.parse import urlparse
sys.path.insert(0, "tools")
import requests, pymupdf
from db import connect
UA = "ZoningTrack (zoningtrack.com)"
c = connect()
_r = {}
def allowed(u):
    h = urlparse(u); b = f"{h.scheme}://{h.netloc}"
    if b not in _r:
        rp = urllib.robotparser.RobotFileParser()
        try: t = requests.get(b + "/robots.txt", timeout=20, headers={"User-Agent": UA}); rp.parse(t.text.splitlines() if t.ok else [])
        except Exception: rp.parse([])
        _r[b] = rp
    return _r[b].can_fetch(UA, u)
def sheets(b):
    d = pymupdf.open(stream=b, filetype="pdf"); return len(d), sum(1 for p in d if max(p.rect.width, p.rect.height) >= 1200)
# (a) CivicPlus packet versions of planning/zoning agendas
rows = c.execute("""select d.id, d.url, d.board, coalesce(pd.sheets, -1) from documents d left join plan_docs pd on pd.document_id = d.id
  where d.url ~ '/AgendaCenter/ViewFile/Agenda/' and d.meeting_date >= current_date - 365
    and (d.board ~* 'planning|zoning' ) order by random() limit 45""").fetchall()
tot = dict(n=0, packet=0, gained=0, agenda_plans=0, packet_plans=0)
for did, url, board, had in rows:
    if not allowed(url): print("A robots", did); continue
    try:
        r = requests.get(url + ("&" if "?" in url else "?") + "packet=true", timeout=90, headers={"User-Agent": UA})
        tot["n"] += 1
        if r.ok and r.content[:4] == b"%PDF":
            pages, big = sheets(r.content)
            a = requests.get(url, timeout=90, headers={"User-Agent": UA}); ap, ab = sheets(a.content) if a.content[:4] == b"%PDF" else (0, 0)
            same = pages == ap
            if not same: tot["packet"] += 1
            if ab: tot["agenda_plans"] += 1
            if big: tot["packet_plans"] += 1
            if big and not ab: tot["gained"] += 1
            print("A", did, board[:30], "| agenda pages", ap, "big", ab, "| packet pages", pages, "big", big, "| same" if same else "")
        else:
            print("A", did, "packet", r.status_code, r.headers.get("content-type", "")[:30])
    except Exception as e: print("A err", did, str(e)[:80])
    time.sleep(2)
print("ATOT", tot)
# (b) Allentown Legistar: attachments on planning items
L = "https://webapi.legistar.com/v1/allentownpa"
ev = requests.get(f"{L}/events", params={"$filter": "EventDate ge datetime'2026-06-01'", "$orderby": "EventDate desc"}, timeout=60, headers={"User-Agent": UA}).json()
plan_ev = [e for e in ev if re.search(r"planning|zoning", e.get("EventBodyName", ""), re.I)][:6]
print("B events", len(ev), "planning/zoning", len(plan_ev), [e["EventBodyName"] for e in plan_ev])
bt = dict(items=0, matters=0, att=0, pdf_plans=0, checked=0)
for e in plan_ev:
    items = requests.get(f"{L}/events/{e['EventId']}/eventitems", params={"AgendaNote": 1, "MinutesNote": 1, "Attachments": 1}, timeout=60, headers={"User-Agent": UA}).json()
    for it in items:
        bt["items"] += 1
        atts = it.get("EventItemMatterAttachments") or []
        if it.get("EventItemMatterId"): bt["matters"] += 1
        for a in atts:
            bt["att"] += 1
            nm = a.get("MatterAttachmentName", ""); link = a.get("MatterAttachmentHyperlink", "")
            if bt["checked"] < 14 and link:
                try:
                    r = requests.get(link, timeout=90, headers={"User-Agent": UA}); bt["checked"] += 1
                    if r.content[:4] == b"%PDF":
                        p, b = sheets(r.content); bt["pdf_plans"] += 1 if b else 0
                        print("B", e["EventBodyName"][:25], e["EventDate"][:10], "|", nm[:60], "| pages", p, "big", b)
                    else: print("B", nm[:60], "not pdf", r.headers.get("content-type", "")[:30])
                    time.sleep(2)
                except Exception as ex: print("B err", str(ex)[:60])
            elif bt["checked"] >= 14:
                print("BN", e["EventBodyName"][:25], "|", nm[:70])
print("BTOT", bt)
