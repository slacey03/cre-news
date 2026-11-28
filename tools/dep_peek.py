"""Dry run: Chester + Delaware county planning (collect only, nothing loaded, no AI); list York's document pages."""
import re, subprocess, sys
subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "chester-county", "delaware-county"])
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = PoliteSession("https://www.ycpc.org")
for page in ["https://www.ycpc.org/198/Reports-Documents", "https://www.ycpc.org/DocumentCenter/Index/30", "https://www.ycpc.org/31/Community-Planning"]:
    try:
        r = s.get(page); soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:70], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        print("PG", page, r.status_code, len(links))
        for t, u in [l for l in links if re.search(r"DocumentCenter|/\d+/|agenda|staff|review|sld|subdiv", l[1], re.I)][:60]: print("   ", repr(t), u[:150])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:150])
