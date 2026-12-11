import sys, re
sys.path.insert(0, "collectors")
from civicplus import PoliteSession, parse_agenda_center, KEEP_BOARD, SKIP_BOARD
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
sess = {}
def S(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    return sess.setdefault(h, PoliteSession(h))
r = S("https://ephrataboro.org").get("https://ephrataboro.org/AgendaCenter")
docs = parse_agenda_center(r.text, "https://ephrataboro.org")
print("EPH parsed", len(docs), sorted(set(d["board"] for d in docs)))
print("EPH kept", [b for b in set(d["board"] for d in docs) if KEEP_BOARD.search(b) and not SKIP_BOARD.search(b)])
soup = BeautifulSoup(r.text, "html.parser")
print("EPH h2", [h.get_text(strip=True)[:40] for h in soup.find_all("h2")][:20])
row = soup.select_one("tr.catAgendaRow"); print("EPH row", str(row)[:900] if row else None)
for u in ["https://www.manheimtownship.org/", "https://www.upperdarby.org/", "https://www.upperuwchlan-pa.gov/", "https://www.twp.ferguson.pa.us/",
          "https://www.wbrandywine.org/", "https://www.moontwp.us/", "https://www.pennsburg.us/", "https://www.peterstownship.com/",
          "https://richland.pa.us/", "https://www.twp.marshall.pa.us/", "https://tarentumboro.com/resources/meetings", "https://www.tredyffrin.gov/Home",
          "https://www.smiddleton.com/", "https://www.statecollegepa.us/"]:
    try:
        r = S(u).get(u); soup = BeautifulSoup(r.text, "html.parser")
        seen = set(); out = []
        for a in soup.find_all("a", href=True):
            l = urljoin(u, a["href"]); t = " ".join(a.get_text(" ", strip=True).split())[:50]
            if l in seen: continue
            if re.search(r"agenda|minute|meeting|planning|zoning|archive|civicclerk|granicus|boarddocs|ecode|municode|docs\.google|laserfiche|edoc", l + " " + t, re.I):
                seen.add(l); out.append(f"{l[:110]} | {t}")
        print("HOME", u, "->", r.url, r.status_code, len(r.text)); [print("     ", x) for x in out[:25]]
    except Exception as e:
        print("HOME", u, "ERR", str(e)[:140])
