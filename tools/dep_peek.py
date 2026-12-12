"""Probe: new plan pages and problem towns."""
import os, sys, re, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
os.environ["LOOKBACK_DAYS"] = "190"
out = subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "peters-washington", "new-hanover-montgomery", "bethel-delaware", "north-heidelberg-berks"], capture_output=True, text=True, timeout=2400)
print(EMAIL.sub("[email]", (out.stdout + out.stderr)[-6000:]))
import json, glob
for k in ["peters-washington", "new-hanover-montgomery", "bethel-delaware", "north-heidelberg-berks"]:
    try:
        d = json.load(open(f"data/{k}/documents.json")); print("\n##", k, len(d))
        for v in list(d.values())[:40]: print("   ", v.get("meeting_date"), v.get("board"), v.get("kind"), (v.get("title") or "")[:60], v.get("pages"))
    except Exception as e: print(k, e)
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
for base, paths in [("https://tobyhannatownshippa.gov", ["/board-of-supervisors-2026/", "/planning-commission-2026/"]),
                    ("https://bennertownship.org", ["/resources/meetings-events/", "/benner-township-board-of-supervisors/"]),
                    ("https://northheidelbergtwp.org", ["/board-of-supervisors-meetings/"])]:
    s = PoliteSession(base)
    for p in paths:
        try:
            r = s.get(base + p); soup = BeautifulSoup(r.text, "html.parser")
            print(f"\n== {base+p} {r.status_code}")
            main = soup.find("main") or soup.find(class_=re.compile("content|entry")) or soup
            for a in main.find_all("a", href=True)[:120]:
                h = urljoin(base + p, a["href"]); t = a.get_text(" ", strip=True)[:60]
                if re.search(r"20(2[4-7])|agenda|minute|\.pdf|meeting", h + t, re.I): print("  ", t, "|", h[:150])
        except Exception as e: print("!", base + p, str(e)[:150])
