"""Probe: East Coventry Munibit categories + download link."""
import re, json, requests, html as H2
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
r = requests.get("https://eastcoventry-pa.gov/agendasandminutes", headers=H, timeout=30)
u = H2.unescape(re.search(r'import mwjsResources from "([^"]+)"', r.text).group(1))
x = requests.get(u, headers=H, timeout=60).text
data = json.JSONDecoder().raw_decode(x, re.search(r"var mwjsMemberData\d+=", x).end())[0]
print("CAT0", json.dumps(data["categories"][:3])[:1500])
print("ETC", data.get("eTCatId"), str(data.get("tc"))[:300], str(data.get("xtc"))[:300])
cats = {}
def walk(c, path):
    for k in c:
        name = k.get("ItemText") or k.get("name") or k.get("text") or k.get("title")
        cid = k.get("eItemId") or k.get("id")
        cats[cid] = path + [str(name)]
        for sub in ("children", "items", "subCategories", "tags"):
            if isinstance(k.get(sub), list): walk(k[sub], path + [str(name)])
walk(data["categories"], [])
print("NCATS", len(cats))
fs = [f for f in data["files"] if (f.get("dispDate") or f.get("fileDateCreated") or "")[:4] >= "2026"]
for f in sorted(fs, key=lambda f: f.get("dispDate") or "")[-60:]:
    print("F", (f.get("dispDate") or "")[:10], f["fileDateCreated"][:10], f["fileTitle"][:50], "|", [" / ".join(cats.get(t["eItemId"], ["?" + t["eItemId"][-6:]])) for t in f["tags"]])
f = [f for f in fs if "Agenda" in f["fileTitle"]][-1]
for k in ("dl", "fileUrl"):
    v = requests.get(f[k], headers=H, timeout=60, allow_redirects=True)
    print("DL", k, v.status_code, v.headers.get("content-type"), v.content[:8], len(v.content), v.url[:90])
