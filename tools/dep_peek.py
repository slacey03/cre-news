"""Probe: candidate plan pages."""
import sys, re
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
urls = ["https://penntwplanco.org/government/departments-information/community-development/development-projects/",
 "https://millcreektwp.org/boards/community-development/development-projects", "https://franconiatownship.org/details/land-development",
 "https://www.tredyffrin.org/Projects", "https://umtownship.org/?p=401388", "https://towamencin.org/information/land-development/",
 "https://www.cranberrytownship.org/610", "https://www.plumstead.org/plan-development.html", "https://schuylkilltwp.org/199/Current-Projects"]
for u in urls:
    try:
        r = PoliteSession(u).get(u)
        soup = BeautifulSoup(r.text, "html.parser")
        docs = []
        for a in soup.find_all("a", href=True):
            h = urljoin(r.url, a["href"]); t = " ".join(a.get_text(" ", strip=True).split())[:70]
            if re.search(r"\.pdf|DocumentCenter/View|/download|drive\.google|dropbox|wp-content/uploads|/media/file|ViewFile|showpublisheddocument", h, re.I): docs.append((t, h))
        print("U", u, r.status_code, r.url, len(r.text), "docs", len(docs))
        for t, h in docs[:25]: print("   D", t, "->", h[:140])
        sub = [a["href"] for a in soup.find_all("a", href=True) if re.search(r"project|develop|plan", a["href"], re.I)]
        print("   SUB", len(sub), sub[:15])
    except Exception as e: print("U", u, "ERR", str(e)[:200])
