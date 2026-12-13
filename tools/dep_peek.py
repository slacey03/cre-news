"""Probe: Middletown Township (Bucks) - what the PC agenda / plan links serve, ZHB page (no robots.txt). Read-only."""
import re, sys, requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup
sys.path.insert(0, "collectors")
from civicplus import UA
import pagewatch as pw

H = "https://www.middletownbucks.org"
for u in [H + "/Government/Boards-Commissions/Planning-Commission/Agendas/12-2-2026-PC-AGENDA",
          H + "/Government/Boards-Commissions/Planning-Commission/Agendas/11-4-2026-PC-AGENDA-Revised",
          "https://www.middletownbucks.org/getattachment/b5e5f829-987e-4218-82b8-db4c1e99f05d/06-SMMC_MRI_Expansion_LD-Set.pdf?lang=en-US"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=60, stream=True)
    head = next(r.iter_content(2048), b"")
    print("GET", r.status_code, r.headers.get("content-type"), r.headers.get("content-length"), r.url[-90:], head[:8])
    r.close()

for u in [H + "/Government/Boards-Commissions/Zoning-Hearing-Board", H + "/Government/Boards-Commissions/Planning-Commission",
          H + "/Community/Township-Info/Land-Developments"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    print(f"\n### {r.status_code} {u} len={len(r.text)}")
    soup = BeautifulSoup(r.text, "html.parser")
    for a in soup.find_all("a", href=True):
        h = urljoin(r.url, a["href"].strip()); t = " ".join(a.get_text(" ").split())[:90]
        if re.search(r"getattachment|\.pdf|/Agendas/|/Minutes/|Decision|Hearing-Board/|Land-Developments/", h, re.I) and not re.search(r"Calendar/20(2[0-4])|Board-of-Supervisors-Meeting", h):
            print("   L", t, "|", h[:200])
    # project text blocks on the Land Developments page
    if "Land-Developments" in u:
        main = soup.find("main") or soup
        txt = " ".join(main.get_text(" ").split())
        print("TEXT:", txt[:3000])
