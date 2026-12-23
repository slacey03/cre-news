"""Probe: North Franklin meetings page; Red Hill picture plans through the new image path."""
import sys, os, re, io, subprocess, requests
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract python-docx", shell=True)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
sys.path.insert(0, os.path.dirname(__file__))
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
for u in ["https://northfranklin.org/contact-north-franklin/meetings/"]:
    r = requests.get(u, timeout=30, headers={"User-Agent": UA}); print("NF", u, r.status_code, len(r.text))
    s = BeautifulSoup(r.text, "html.parser")
    for a in s.find_all("a", href=True):
        t = " ".join(a.get_text(" ", strip=True).split())[:70]; h = urljoin(u, a["href"])
        if re.search(r"minute|agenda|meeting|planning|zoning|\.pdf|uploads", h + t, re.I): print("   ", t, h)
import plan_sheets as ps
for u in ["https://www.redhillborough.org/DocumentCenter/View/458", "https://www.redhillborough.org/DocumentCenter/View/448"]:
    b = requests.get(u, timeout=60, headers={"User-Agent": UA}).content
    from PIL import Image
    print("RH", u, len(b), Image.open(io.BytesIO(b)).size)
    pdf = ps.image_pdf(b); print("  pdf?", pdf[:4])
    if pdf.startswith(b"%PDF"):
        n, tot, out = ps.sheets_of(pdf); print("  sheets", n, tot, [(o[0], o[1], o[2], o[4], o[5]) for o in out])
r = subprocess.run("LOOKBACK_DAYS=190 timeout 900 python -u collectors/pagewatch.py red-hill-montgomery-plans", shell=True, capture_output=True, text=True)
print("RUN"); print(r.stdout[-3000:]); print(r.stderr[-1500:])
