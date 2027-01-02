"""Probe: Munibit viewBlob variants."""
import re, json, requests, html as H2
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
r = requests.get("https://www.eastcoventry-pa.gov/agendasandminutes", headers=H, timeout=30)
u = H2.unescape(re.search(r'import mwjsResources from "([^"]+)"', r.text).group(1))
x = requests.get(u, headers=H, timeout=60).text
data = json.JSONDecoder().raw_decode(x, re.search(r"var mwjsMemberData\d+=", x).end())[0]
f = [f for f in data["files"] if "January 4 2027 Agenda" in f["fileTitle"]][0]
i = re.search(r"[?&]i=([^&]+)", f["fileUrl"]).group(1)
v = requests.get(f["fileUrl"], headers=H, timeout=60)
print("VIEWER", v.url)
inner = [m for m in re.findall(r"/api/blob/viewBlob\?i=[^\"'\s&]+", v.text)]
print("INNER", inner[:3], "I", i)
cands = [f"https://www.eastcoventry-pa.gov/api/blob/viewBlob?i={i}", f"https://www.eastcoventry-pa.gov/api/blob/viewBlob?i={i.replace('%2F', '%2f')}",
         f"https://app.membershipware.com/api/blob/viewBlob?i={i}"] + ["https://www.eastcoventry-pa.gov" + H2.unescape(m) for m in inner if i[:10] in m]
for c in dict.fromkeys(cands):
    for hdr in ({}, {"Referer": v.url}):
        d = requests.get(c, headers=dict(H, **hdr), timeout=60, allow_redirects=False)
        print("TRY", bool(hdr), d.status_code, d.headers.get("content-type"), d.headers.get("location", "")[:80], d.content[:8], c[:110])
m = re.search(r".{0,400}linkUrl\s*=.{0,300}", v.text, re.S)
print("LINKURL", m.group(0)[:700] if m else None)
