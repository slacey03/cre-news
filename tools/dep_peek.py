"""Probe (read-only): why some CivicPlus Agenda Centers parse to 0 documents (staged states dry run)."""
import re, sys, requests
sys.path.insert(0, "collectors")
from civicplus import UA, parse_agenda_center
from bs4 import BeautifulSoup
s = requests.Session(); s.headers["User-Agent"] = UA
for base in ["https://www.roanokecountyva.gov", "https://www.newarkde.gov", "https://www.smithtownny.gov"]:
    try: r = s.get(base + "/AgendaCenter", timeout=60)
    except Exception as e: print("E", base, str(e)[:80]); continue
    soup = BeautifulSoup(r.text, "html.parser")
    print("A", base, r.status_code, len(r.text), "docs", len(parse_agenda_center(r.text, base)),
          "tables", len(soup.select("table[id^=table]")), "rows", len(soup.select("tr.catAgendaRow")),
          "h2 panels", len(soup.select("h2[aria-controls^=category-panel-]")), "ViewFile", r.text.count("/ViewFile/"))
    for m in re.findall(r"(UpdateCategoryList|AgendaCenter/Search[^\"']{0,80}|changeYear\([^)]*\)|catID[^\"'&]{0,30}|data-[a-z]*cat[a-z]*=\"[^\"]+\")", r.text)[:12]: print("M", m[:120])
    for h in soup.select("h2")[:12]: print("H2", " ".join(h.get_text(" ", strip=True).split())[:60], h.attrs.get("aria-controls"), h.attrs.get("id"))
    for row in soup.select("tr.catAgendaRow")[:2]: print("ROW", str(row)[:600])
    i = r.text.find("catAgendaRow"); print("CTX", r.text[max(0, i - 1500):i + 300].replace("\n", " ")[:1800] if i > 0 else "-")
