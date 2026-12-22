"""Probe: test Warrington on the Revize collector; list its board pages' links."""
import sys, os, subprocess, json, re, requests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract", shell=True)
for u in ["https://warringtontownship.org/departments/planning_development_zoning/planning_commission.php",
          "https://warringtontownship.org/departments/planning_development_zoning/upcoming_zoning_hearing_board_applications.php",
          "https://warringtontownship.org/local_government/advisory_boards/zoning_hearing_board.php",
          "https://warringtontownship.org/local_government/board_of_supervisors.php"]:
    try:
        r = requests.get(u, timeout=30, headers={"User-Agent": UA}); s = BeautifulSoup(r.text, "html.parser")
        L = [(" ".join(a.get_text(" ", strip=True).split())[:70], urljoin(u, a["href"])) for a in s.find_all("a", href=True)]
        P = [l for l in L if re.search(r"\.pdf|/download/", l[1], re.I)]
        print("PAGE", u, r.status_code, len(P)); [print("  P", l) for l in P[:25]]
        [print("  S", l) for l in L if re.search(r"agenda|minute|supervisor", l[0], re.I)][:10]
    except Exception as e: print("ERR", u, e)
r = subprocess.run("LOOKBACK_DAYS=365 timeout 1500 python -u collectors/revize.py warrington-bucks", shell=True, capture_output=True, text=True)
print("RUN"); print(r.stdout[-5000:]); print(r.stderr[-1500:])
