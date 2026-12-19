"""Probe (read-only): do Allentown's Legistar planning items carry plan attachments?"""
import requests, re
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
s = requests.Session(); s.headers["User-Agent"] = UA
B = "https://webapi.legistar.com/v1/allentownpa"
ev = s.get(f"{B}/events", params={"$filter": "EventDate ge datetime'2026-06-01'", "$orderby": "EventDate desc"}, timeout=30).json()
pcs = [e for e in ev if re.search(r"planning|zoning", e["EventBodyName"], re.I)][:4]
tot = 0
for e in pcs:
    items = s.get(f"{B}/events/{e['EventId']}/eventitems", params={"AgendaNote": 1, "MinutesNote": 1, "Attachments": 1}, timeout=30).json()
    print("T EVENT", e["EventBodyName"], e["EventDate"][:10], "items", len(items), "| agenda file:", bool(e.get("EventAgendaFile")))
    for it in items:
        atts = it.get("EventItemMatterAttachments") or []
        if it.get("EventItemMatterId") or atts:
            names = [(a.get("MatterAttachmentName") or "")[:50] for a in atts]
            tot += len(atts)
            if atts: print("T    ", (it.get("EventItemTitle") or "")[:70].replace("\n"," "), "|", len(atts), names[:4])
print("T total attachments", tot)
print("T robots", s.get("https://webapi.legistar.com/robots.txt", timeout=20).text[:200].replace("\n"," | "))
print("T robots2", s.get("https://allentownpa.legistar.com/robots.txt", timeout=20).text[:200].replace("\n"," | "))
