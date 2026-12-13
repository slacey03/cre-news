"""Probe: CivicPlus Agenda Centers that list only 1 row (VA, staged dry run). Robots checked. Read-only."""
import re, sys, urllib.robotparser, requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup
sys.path.insert(0, "collectors")
from civicplus import UA, parse_agenda_center

for base in ["https://www.charlottesville.gov", "https://www.lynchburgva.gov", "https://www.warrencountyva.gov"]:
    rp = urllib.robotparser.RobotFileParser(); rp.parse(requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=30).text.splitlines())
    u = base + "/AgendaCenter"
    if not rp.can_fetch(UA, u): print("ROBOTS blocks", u); continue
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    soup = BeautifulSoup(r.text, "html.parser")
    print(f"\n### {base} {r.status_code} rows={r.text.count('catAgendaRow')} parsed={len(parse_agenda_center(r.text, base))}")
    print(" h2 categories:", [h.get_text(' ', strip=True)[:40] for h in soup.select("h2")][:25])
    print(" aria-controls:", [h.get('aria-controls') for h in soup.select("h2[aria-controls]")][:10])
    print(" tables:", [t.get('id') for t in soup.select("table")][:10])
    row = soup.select_one("tr.catAgendaRow"); print(" row:", str(row)[:600] if row else None)
    for m in sorted(set(re.findall(r"/AgendaCenter/[A-Za-z]+(?:/[A-Za-z]+)?", r.text)))[:20]: print("  ep", m)
    print(" js:", [x[:200] for x in re.findall(r"(?:UpdateCategoryList|changeYear|ajax)[^\n]{0,200}", r.text)][:5])
    for su in [base + "/AgendaCenter/Search/?term=&CIDs=all&startDate=01/01/2026&endDate=12/31/2026&dateRange=&dateSelector=",]:
        if not rp.can_fetch(UA, su): print(" ROBOTS blocks search"); continue
        s = requests.get(su, headers={"User-Agent": UA}, timeout=60)
        print(f" SEARCH {s.status_code} rows={s.text.count('catAgendaRow')} parsed={len(parse_agenda_center(s.text, base))} viewfile={s.text.count('/ViewFile/')} len={len(s.text)}")
        ss = BeautifulSoup(s.text, "html.parser")
        print("  search h2:", [h.get_text(' ', strip=True)[:40] for h in ss.select("h2")][:15])
        print("  search sample:", [a['href'][:80] for a in ss.select("a[href*='/ViewFile/']")][:5])
