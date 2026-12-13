"""Probe: how Erie's eCode360 library lists documents (robots.txt allows our collector). Read-only."""
import re, sys, json, requests, collections
sys.path.insert(0, "collectors")
from civicplus import UA
u = "https://ecode360.com/ER3969/documents/Agendas?category=Zoning%20(Planning%20Commission)"
h = requests.get(u, headers={"User-Agent": UA}, timeout=40).text
print("T public pdf ids:", len(set(re.findall(r"ER3969/public/(\d+)\.pdf", h))))
for pat in [r"/documents/ER3969/public/\d+\.pdf", r"documentId[^,]{0,40}", r"data-[a-z-]*id=\"\d+\"", r"\"title\":\"[^\"]{0,80}", r"/api/[^\"' ]{0,80}", r"\.json[^\"' ]{0,40}"]:
    m = re.findall(pat, h); print("T", pat, len(m), m[:5])
i = h.find("Zoning (Hearing Board)"); print("T context:", re.sub(r"\s+", " ", h[i-200:i+1500]) if i > 0 else "none")
scripts = re.findall(r"<script[^>]*src=\"([^\"]+)\"", h); print("T scripts:", scripts[:12])
