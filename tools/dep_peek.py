"""Probe: list plan pages."""
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import PoliteSession, UA
from urllib.parse import urljoin, urlparse, unquote
from bs4 import BeautifulSoup
for u in """https://jenkintownboro.com/zoning-and-land-development-applications/
https://swataratwp.com/active-land-development-subdivision-plans/
https://www.uwchlan.com/311/Proposed-Subdivision-and-Land-Developmen
https://www.buckinghampa.org/210/Proposed-Development
https://www.redhillborough.org/1233/Borough-and-Land-Development-Projects
https://twp.patton.pa.us/172/Land-Development-Plans
https://www.downingtown.org/313/Proposed-Land-Developments-Subdivisions
https://www.limerickpa.org/437/Conditional-Use-Hearings
https://www.westbradford.org/314/Subdivision-Land-Development-Plans---Und
https://www.archbaldpa.gov/departments/conditional_use_applications/index.php
https://www.columbiapa.net/departments/mcginness_redevelopment_plans/index.php""".split():
    try:
        b=urlparse(u); s=PoliteSession(f"{b.scheme}://{b.netloc}"); r=s.get(u); sp=BeautifulSoup(r.text,"html.parser"); print("##",u,r.status_code,"docs ok",s.rp.can_fetch(UA,f"{b.scheme}://{b.netloc}/DocumentCenter/View/1"))
        seen=set()
        for a in sp.find_all("a",href=True):
            h=urljoin(r.url,a["href"].strip()).split("#")[0]
            if h in seen or not re.search(r"\.pdf|DocumentCenter/View|/DocumentCenter/Index",h,re.I): continue
            seen.add(h); row=a.find_parent(["tr","li","p"]); print(" ",a.get_text(" ",strip=True)[:60],"|",unquote(h).split("//",1)[1].split("/",1)[1][-95:],"|",(" ".join(row.get_text(" ",strip=True).split())[:70] if row else ""))
    except Exception as e: print("ERR",u,str(e)[:200])
