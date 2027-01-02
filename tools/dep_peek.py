"""Probe: East Coventry Munibit file download + category map."""
import re, json, requests, html as H2
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
r = requests.get("https://eastcoventry-pa.gov/agendasandminutes", headers=H, timeout=30)
u = H2.unescape(re.search(r'import mwjsResources from "([^"]+)"', r.text).group(1))
x = requests.get(u, headers=H, timeout=60).text
data = json.JSONDecoder().raw_decode(x, re.search(r"var mwjsMemberData\d+=", x).end())[0]
cats = {c["catId"]: c for c in data["categories"]}
def path(cid):
    out = []
    while cid in cats:
        out.insert(0, cats[cid]["name"]); cid = cats[cid]["parentId"]
    return " / ".join(out)
seen = {}
for f in data["files"]:
    if (f.get("dispDate") or "")[:4] >= "2026":
        for t in f["tags"]:
            base = re.sub(r"-\d{4}$", "", t["eItemId"])
            seen.setdefault(t["eItemId"], (path(base) or "?", t["eItemId"].endswith(tuple("0123456789"))))
for k, v in seen.items(): print("TAG", k[-14:], v)
f = [f for f in data["files"] if "January 4 2027 Agenda" in f["fileTitle"]][0]
v = requests.get(f["fileUrl"], headers=H, timeout=60)
for m in re.finditer(r"[^\"'\s]*(viewBlob|/api/blob/[a-zA-Z]+)[^\"'\s]*", v.text): print("VB", m.group(0)[:200])
for m in re.finditer(r".{0,160}(url:|fileName|previewFile|content:\s*\{).{0,200}", v.text): print("JS", m.group(0)[:360])
for hdr in ({"Referer": "https://www.eastcoventry-pa.gov/"}, {"Referer": "https://www.eastcoventry-pa.gov/", "Origin": "https://www.eastcoventry-pa.gov"}):
    d = requests.get(f["dl"], headers=dict(H, **hdr), timeout=60)
    print("DL", d.status_code, d.headers.get("content-type"), d.content[:60])
