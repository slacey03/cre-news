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
PAT = re.compile(r"land.?develop|subdivision|development.?(projects|activity|applications|review|updates|plans)|current.?(projects|development)|projects|pending.?(plans|applications)|plan.?review", re.I)
def sm(s, base, u, depth=0):
    r = s.get(u)
    if r is None or r.status_code != 200 or "<" not in r.text[:200]: return []
    locs = re.findall(r"<loc>\s*([^<\s]+)", r.text)
    out = []
    for l in locs:
        if l.endswith(".xml") and depth < 1 and re.search(r"page|post|sitemap", l): out += sm(s, base, l, depth + 1)
        else: out.append(l)
    return out
for k, base in BASES.items():
    try:
        s = PoliteSession(base)
        urls = []
        for p in ["/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml"]:
            urls = sm(s, base, base + p)
            if urls: break
        hits = sorted(set(u for u in urls if PAT.search(u)))
        print("SM", k, len(urls), len(hits))
        for u in hits[:12]: print("  HIT", u)
    except Exception as e: print("SM", k, "ERR", str(e)[:120])
for u in ["https://eastlampetertownship.org/departments/buildingzoning/planning-projects/", "https://www.easthanovertwpdcpa.org/CivicAlerts.aspx?AID=17", "https://www.readingpa.gov/planning-and-land-development", "https://newberrytwp.com/land-development"]:
    s = PoliteSession("https://" + urlparse(u).netloc)
    r = s.get(u)
    print("DETAIL", u, getattr(r, "status_code", None))
    if r is not None and r.status_code == 200:
        for m in re.finditer(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', r.text, re.S | re.I):
            t = re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip()
            h = m.group(1)
            if re.search(r"\.pdf|DocumentCenter|uploads|plan|develop|subdiv", h + t, re.I): print("   L", h[:150], "|", t[:80])
