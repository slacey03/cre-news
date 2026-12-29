"""Probe: look for land-development / plan pages on towns with many projects but no plans."""
import sys, re, json
sys.path.insert(0, "collectors")
from urllib.parse import urljoin, urlparse
from civicplus import PoliteSession
BASES = {"antrim-franklin": "https://www.twp.antrim.pa.us", "reading": "https://www.readingpa.gov", "easton": "https://www.easton-pa.com",
 "lower-nazareth": "https://www.lowernazarethtownship.org", "paradise-monroe": "https://www.paradisetownship.com", "millcreek-erie": "https://www.millcreektownship.com",
 "adams-butler": "https://adamstwp.org", "spring-berks": "https://www.springtwpberks.org", "east-lampeter-lancaster": "https://eastlampetertownship.org",
 "east-brandywine-chester": "https://www.ebrandywine.org", "norristown-montgomery": "https://www.norristown.org", "chartiers-washington": "http://www.chartierstwp.com",
 "franklin-park-allegheny": "https://www.franklinparkborough.us", "middle-smithfield-monroe": "https://www.middlesmithfieldtownship.com", "newberry-york": "https://newberrytwp.com",
 "bern-berks": "http://www.berntownship.org", "forks": "https://www.forkstownship.org", "west-goshen-chester": "https://www.westgoshen.org", "kennett-chester": "https://www.kennett.pa.us",
 "cecil-washington": "https://www.ceciltownship-pa.gov", "warwick-lancaster": "https://www.warwicktownship.org", "east-hanover-dauphin": "https://www.easthanovertwpdcpa.org",
 "hempfield-westmoreland": "https://www.hempfieldtwp.com", "findlay-allegheny": "https://www.findlay.pa.us"}
PAT = re.compile(r"land.?develop|subdivision|development.?(projects|activity|applications|review|updates)|current.?projects|plans?.?(under|for).?review|pending.?(plans|applications)|projects", re.I)
for k, base in BASES.items():
    try:
        s = PoliteSession(base)
        r = s.get(base + "/")
        if r is None or getattr(r, "status_code", 0) != 200:
            print("SITE", k, "no", getattr(r, "status_code", r)); continue
        links = set()
        for m in re.finditer(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', r.text, re.S | re.I):
            h, t = m.group(1), re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip()
            if PAT.search(h) or PAT.search(t):
                u = urljoin(r.url, h)
                if urlparse(u).netloc.split(":")[0].endswith(urlparse(base).netloc.replace("www.", "")): links.add((u, t[:60]))
        print("SITE", k, r.url, len(links))
        for u, t in sorted(links)[:8]:
            try:
                p = s.get(u)
                body = p.text if p is not None and p.status_code == 200 else ""
                pdfs = re.findall(r'href="([^"]+?(?:\.pdf|DocumentCenter/View/\d+|getattachment[^"]*|/download[^"]*))"', body, re.I)
                plans = [x for x in pdfs if re.search(r"plan|sketch|site|subdiv|land", x, re.I)]
                print("  PAGE", getattr(p, "status_code", None), u, "|", t, "| pdfs", len(pdfs), "planish", len(plans), plans[:3])
            except Exception as e: print("  PAGE ERR", u, str(e)[:100])
    except Exception as e: print("SITE", k, "ERR", str(e)[:150])
