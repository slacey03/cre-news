import sys, re
sys.path.insert(0, "collectors")
from civicplus import PoliteSession, parse_agenda_center, KEEP_BOARD, SKIP_BOARD
import pagewatch
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
sess = {}
def S(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    return sess.setdefault(h, PoliteSession(h))
r = S("https://ephrataboro.org").get("https://ephrataboro.org/AgendaCenter")
docs = parse_agenda_center(r.text, "https://ephrataboro.org")
keep = [d for d in docs if KEEP_BOARD.search(d["board"]) and not SKIP_BOARD.search(d["board"])]
print("EPH", len(docs), len(keep), sorted(set(d["board"] for d in keep)), max(d["meeting_date"] for d in keep) if keep else None)
DC = {"doc": r"DocumentCenter/View/\d+|\.pdf"}
for u, board, opts in [
    ("https://www.manheimtownship.org/Archive.aspx", None, {"doc": r"Archive\.aspx\?ADID="}),
    ("https://www.upperuwchlan-pa.gov/archive.aspx", None, {"doc": r"Archive\.aspx\?ADID="}),
    ("https://www.upperdarby.org/476/Agendas-Minutes", None, DC),
    ("https://www.twp.ferguson.pa.us/1253/Meeting-Agendas-Minutes", None, DC),
    ("https://www.moontwp.us/129", None, DC),
    ("https://richland.pa.us/129/Agendas-Minutes", None, DC),
    ("https://www.smiddleton.com/2147/Agendas-Minutes", None, DC),
    ("https://www.twp.marshall.pa.us/DocumentCenter/Index/23", None, DC),
    ("https://tarentumboro.com/resources/meetings", "Borough Council", {}),
    ("https://www.tredyffrin.gov/Boards-Commissions/Board-of-Supervisors/Board-of-Supervisors-Meetings", "Board of Supervisors", {}),
    ("https://www.tredyffrin.gov/Boards-Commissions/Planning-Commission/Planning-Commission-Meetings", "Planning Commission", {}),
    ("https://www.tredyffrin.gov/Boards-Commissions/Zoning-Hearing-Board/Zoning-Hearing-Board-Meetings", "Zoning Hearing Board", {})]:
    try:
        r = S(u).get(u)
        d = pagewatch.find_docs(r.text, u, board, opts)
        new = sorted(d, key=lambda x: x["meeting_date"])[-3:]
        print("PG", u, r.status_code, len(r.text), "docs", len(d), "boards", sorted(set(x["board"] for x in d)), [(x["meeting_date"], x["title"][:35], x["url"][-50:]) for x in new])
        if len(d) < 3:
            soup = BeautifulSoup(r.text, "html.parser"); seen = set()
            for a in soup.find_all("a", href=True):
                l = urljoin(u, a["href"]); t = " ".join(a.get_text(" ", strip=True).split())[:50]
                if l not in seen and re.search(r"AMID|ADID|DocumentCenter|\.pdf|Meeting|Agenda|Minute|20\d\d", l + t, re.I):
                    seen.add(l); print("     ", l[:120], "|", t)
    except Exception as e:
        print("PG", u, "ERR", str(e)[:140])
