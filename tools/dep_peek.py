"""Read-only: CivicClerk past meetings and their published files (Muhlenberg)."""
import requests, json
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
A = "https://muhlenbergtwppa.api.civicclerk.com/v1"
u = A + "/Events?$filter=startDateTime ge 2025-06-01T00:00:00Z and startDateTime le 2026-12-03T00:00:00Z&$orderby=startDateTime desc&$top=40"
d = requests.get(u, headers={"User-Agent": UA, "Accept": "application/json"}, timeout=40).json()
items = d.get("value", [])
print("PAST", len(items), "| next:", d.get("@odata.nextLink", "")[:120])
shown = 0
for e in items:
    pf = e.get("publishedFiles") or []
    print("  ", e["startDateTime"][:10], "|", e["eventName"][:50], "|", e["categoryName"], "| files:", [(f.get("type"), f.get("name"), f.get("fileId")) for f in pf][:3])
    if pf and shown < 1:
        print("FILEKEYS", list(pf[0].keys())); shown = 1
        fid = pf[0]["fileId"]
        for url in [f"{A}/Meetings/GetMeetingFileStream(fileId={fid},plainText=false)", f"{A}/Meetings/GetMeetingFile(fileId={fid},plainText=false)"]:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=60)
            print("DL", url[-60:], r.status_code, r.headers.get("content-type"), len(r.content), r.content[:8])
