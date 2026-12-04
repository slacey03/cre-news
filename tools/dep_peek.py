"""Read-only: CivicClerk portal for Muhlenberg — robots rules and the public events/files API."""
import requests, json, urllib.robotparser as rp
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
T = "muhlenbergtwppa"
for host in [f"https://{T}.portal.civicclerk.com", f"https://{T}.api.civicclerk.com"]:
    try:
        t = requests.get(host + "/robots.txt", headers={"User-Agent": UA}, timeout=30)
        p = rp.RobotFileParser(); p.parse(t.text.splitlines())
        print("ROBOTS", host, t.status_code, "allowed /:", p.can_fetch(UA, host + "/"), "| v1:", p.can_fetch(UA, host + "/v1/Events"), "|", t.text[:160].replace("\n", " ¶ "))
    except Exception as e:
        print("ROBOTS", host, "ERR", str(e)[:100])
u = f"https://{T}.api.civicclerk.com/v1/Events?$filter=startDateTime ge 2024-12-01T00:00:00Z&$orderby=startDateTime desc&$top=15"
r = requests.get(u, headers={"User-Agent": UA, "Accept": "application/json"}, timeout=40)
print("EVENTS", r.status_code, r.headers.get("content-type"))
try:
    d = r.json(); items = d.get("value", d) if isinstance(d, dict) else d
    print("COUNT", len(items), "| keys:", list(items[0].keys())[:25] if items else None)
    for e in items[:15]:
        print("  ", str(e.get("startDateTime"))[:10], "|", e.get("eventName") or e.get("name"), "|", e.get("categoryName"), "| files:", [ (f.get("type"), f.get("fileId")) for f in (e.get("publishedFiles") or [])][:3])
except Exception as ex:
    print("BODY", r.text[:300])
