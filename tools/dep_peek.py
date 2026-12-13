"""Probe: try likely eCode360 document-list endpoints for Erie (robots.txt checked). Read-only."""
import re, sys, json, urllib.robotparser, requests
sys.path.insert(0, "collectors")
from civicplus import UA
rp = urllib.robotparser.RobotFileParser(); rp.parse(requests.get("https://ecode360.com/robots.txt", headers={"User-Agent": UA}).text.splitlines())
for u in ["https://ecode360.com/api/ER3969/pub-doc/2918", "https://ecode360.com/api/ER3969/pub-docs/2918", "https://ecode360.com/api/ER3969/pub-doc-type/2918",
          "https://ecode360.com/api/ER3969/pub-doc/2918/documents", "https://ecode360.com/api/customer/ER3969/pub-doc/2918", "https://ecode360.com/api/ER3969/documents/2918"]:
    ok = rp.can_fetch(UA, u)
    if not ok: print("T blocked by robots:", u); continue
    r = requests.get(u, headers={"User-Agent": UA, "Accept": "application/json"}, timeout=30)
    print("T", r.status_code, r.headers.get("content-type", "")[:30], u, "::", r.text[:300].replace("\n", " "))
