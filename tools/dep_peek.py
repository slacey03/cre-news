"""Probe: find how eCode360's script loads the document list (read-only)."""
import re, sys, requests
sys.path.insert(0, "collectors")
from civicplus import UA
js = requests.get("https://ecode360.com/static/index-BfmGV3wo.js", headers={"User-Agent": UA}, timeout=60).text
for kw in ["origExtension", "fetch(`/${", "/api/", "PublicDocument", "documentsByType", "pub-doc"]:
    for m in list(re.finditer(re.escape(kw), js))[:3]:
        i = m.start(); print("T", kw, "::", re.sub(r"\s+", " ", js[max(0,i-300):i+200]))
h = requests.get("https://ecode360.com/ER3969/documents/Agendas", headers={"User-Agent": UA}, timeout=40).text
for m in re.finditer(r'data-[a-z-]+="[^"]{0,120}"', h): print("T attr:", m.group(0)[:160])
