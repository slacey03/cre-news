"""Probe: new plan pages through the real collector (Whitpain, Bristol, Whitemarsh, Upper Gwynedd, Limerick)."""
import subprocess
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract python-docx", shell=True)
r = subprocess.run("timeout 2700 python -u collectors/pagewatch.py whitpain-montgomery-plans bristol-bucks-plans whitemarsh-montgomery-plans upper-gwynedd-montgomery-plans limerick-montgomery-plans",
                   shell=True, capture_output=True, text=True)
print("RUN"); print(r.stdout[-12000:]); print(r.stderr[-2000:])
