"""Probe: East Coventry Munibit modules -> files per board."""
import re, json, requests, html as H2
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
r = requests.get("https://eastcoventry-pa.gov/agendasandminutes", headers=H, timeout=30)
flat = re.sub(r"<script[^>]*src=\"(https://app\.membershipware\.com/api/public/mwjsResources\?[^\"]+)\"[^>]*>", r" @@\1@@ ", r.text)
for m in re.finditer(r'import mwjsResources from "([^"]+)"', r.text):
    pre = re.sub(r"<[^>]+>", " ", r.text[max(0, m.start() - 600):m.start()])
    label = " ".join(pre.split())[-60:]
    u = H2.unescape(m.group(1))
    x = requests.get(u, headers=H, timeout=60).text
    jm = re.search(r"var mwjsMemberData\d+=(\{.*?\});\s*(var|\n|$)", x, re.S)
    print("MOD", label[-45:], "| len", len(x), "| json?", bool(jm), "| tail", x[-300:].replace("\n", " ")[:300] if not jm else "")
    if not jm: continue
    try:
        data = json.loads(jm.group(1))
    except Exception as e:
        print("  JSONERR", e, jm.group(1)[-200:]); continue
    print("  KEYS", list(data.keys())[:10], {k: len(v) for k, v in data.items() if isinstance(v, list)})
    fs = data.get("files", [])
    fs = sorted(fs, key=lambda f: f.get("dispDate") or f.get("fileDateCreated") or "")
    for f in fs[-6:]:
        print("   F", f.get("dispDate"), f.get("fileDateCreated", "")[:10], f.get("fileTitle", "")[:45], "|", f.get("fileType"), [t.get("eItemId", "")[-8:] for t in f.get("tags", [])])
    if label.endswith("Supervisors") or "Planning" in label:
        v = requests.get(fs[-1]["fileUrl"], headers=H, timeout=60)
        print("   VIEW", v.status_code, v.headers.get("content-type"), v.content[:8], len(v.content))
