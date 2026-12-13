"""Probe: find the eCode360 public-documents list endpoint in its page script (read-only)."""
import re, sys, requests
sys.path.insert(0, "collectors")
from civicplus import UA
js = requests.get("https://ecode360.com/static/index-BfmGV3wo.js", headers={"User-Agent": UA}, timeout=60).text
print("T js size", len(js))
hits = set()
for m in re.finditer(r"[\"'`](/[A-Za-z0-9_\-/\$\{\}\.]*(?:document|pubdoc|public)[A-Za-z0-9_\-/\$\{\}\.?=&]*)[\"'`]", js, re.I):
    hits.add(m.group(1))
for h in sorted(hits)[:60]: print("T path:", h)
for kw in ["pubDocs", "publicDocuments", "documentTypes", "/documents/"]:
    i = js.find(kw); print("T ctx", kw, re.sub(r"\s+", " ", js[max(0,i-150):i+250]) if i > 0 else "none")
