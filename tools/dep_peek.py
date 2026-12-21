"""Probe: test collector fixes; Pine portal."""
import sys, os, re, subprocess, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract",shell=True)
for c in ["pagewatch.py benner-centre brecknock-lancaster north-heidelberg-berks stockertown lehighton-carbon","civicclerk.py south-middleton-cumberland"]:
    r=subprocess.run("timeout 1500 python collectors/"+c,shell=True,capture_output=True,text=True); print("RUN",c); print(r.stdout[-6000:]); print(r.stderr[-600:])
from civicplus import PoliteSession
for b,u in [("https://www.twp.pine.pa.us","/379/Agendas-Minutes"),("https://www.northstrabanetwp.com","/158/Agendas-Minutes")]:
    t=PoliteSession(b).get(b+u).text; print(b,sorted(set(re.findall(r"[\w.-]*(?:civicclerk|civicweb|granicus|municode|boarddocs|legistar|escribe|novus|onbase|laserfiche|sharepoint|dropbox|box\.com)[\w./?=&-]*",t,re.I)))[:20])
    m=re.search(r"Agendas (?:&amp;|&) Minutes(?!.*Agendas (?:&amp;|&) Minutes)",t,re.S); from bs4 import BeautifulSoup
    x=" ".join(BeautifulSoup(t,"html.parser").get_text(" ",strip=True).split()); i=x.rfind("To view past"); print(x[max(0,i-900):i+500] if i>0 else x[-1500:])
