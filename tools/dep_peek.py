"""Probe: look for land-development / plan pages on towns with many projects but no plans."""
import sys, re, json
sys.path.insert(0, "collectors")
from urllib.parse import urljoin, urlparse
from civicplus import PoliteSession
PAGES = ["https://www.kennett.pa.us/233/Subdivision-Land-Developments", "https://www.kennett.pa.us/418/Kydd-Subdivision",
 "https://www.findlay.pa.us/417/Current-Land-Development", "https://www.norristown.gov/295/Subdivisions-Land-Development",
 "https://www.twp.antrim.pa.us/263/Subdivision-Land-Development", "https://www.forkstownship.org/200/Current-Projects",
 "https://www.easton-pa.com/255/Current-Projects", "https://www.middlesmithfieldtownship.com/326/Plans-Projects",
 "https://www.hempfieldtwp.com/379/Projects-Plans", "https://www.warwicktownship.org/1247/Projects",
 "https://www.springtwpberks.org/subdivision-land-development"]
for u in PAGES:
    s = PoliteSession("https://" + urlparse(u).netloc)
    r = s.get(u)
    print("DETAIL", u, getattr(r, "status_code", None))
    if r is None or r.status_code != 200: continue
    m = re.search(r'(id="(?:page|moduleContent|contentarea|main)[^"]*".*)', r.text, re.S)
    txt = m.group(1) if m else r.text
    n = 0
    for m in re.finditer(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', txt, re.S | re.I):
        t = re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip(); h = m.group(1)
        if re.search(r"DocumentCenter|\.pdf|/\d{3,4}/[A-Z]|getattachment|uploads|drive|dropbox|sharefile", h, re.I) and not re.search(r"Agenda|Minutes|Calendar|Contact|/FAQ|Directory", h):
            print("   L", h[:120], "|", t[:90]); n += 1
            if n > 40: break
