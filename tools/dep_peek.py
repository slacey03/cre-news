"""Probe: Chester County SLD activity map layers (attachments? plan links?)."""
import json, requests
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
g = lambda u, **p: requests.get(u, params=dict(f="json", **p), headers=H, timeout=60).json()
app = g("https://www.arcgis.com/sharing/rest/content/items/d66b7a5803184f20bff2eb70e9c5a0ce/data")
wm = (app.get("values") or {}).get("webmap") or app.get("map", {}).get("itemId")
print("WEBMAP", wm, str(app)[:300])
data = g(f"https://www.arcgis.com/sharing/rest/content/items/{wm}/data")
for l in data.get("operationalLayers", []):
    u = l.get("url"); print("LAYER", l.get("title"), u)
    if not u: continue
    meta = g(u)
    print("   META hasAttachments", meta.get("hasAttachments"), "fields", [f["name"] for f in meta.get("fields", [])][:40])
    q = g(u + "/query", where="1=1", outFields="*", resultRecordCount=3, orderByFields="OBJECTID DESC", returnGeometry="false")
    for f in q.get("features", []): print("   ROW", json.dumps(f["attributes"])[:600])
    print("   COUNT", g(u + "/query", where="1=1", returnCountOnly="true"))
