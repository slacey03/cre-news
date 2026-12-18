"""Probe (read-only): why Lehigh Valley towns aren't collecting. Homepage, robots.txt, website system, agenda links."""
import re, requests
from urllib.parse import urljoin, urlparse
from urllib import robotparser
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
T = [("catasauqua","https://www.catasauqua.org"),("coopersburg","https://www.coopersburgborough.org"),("fountain-hill","https://www.fountainhill.org"),
("heidelberg","https://www.heidelberglehigh.org"),("lower-milford","https://www.lowermilford.org"),("lowhill","https://www.lowhilltownship.org"),
("lynn","https://www.lynntwp.org"),("salisbury","https://www.salisburylehighpa.gov"),("south-whitehall","https://www.southwhitehall.com"),
("upper-macungie","https://www.uppermac.org"),("bangor","https://bangorborough.org"),("bath","https://www.bathborough.org"),
("chapman","https://www.chapmanborough.com"),("east-bangor","https://www.eastbangorborough.org"),("freemansburg","https://boroughoffreemansburg.org"),
("glendon","https://glendonboro.com"),("hellertown","https://www.hellertownborough.org"),("north-catasauqua","https://www.northcatasauqua.org"),
("northampton-boro","https://www.northamptonboro.com"),("pen-argyl","https://www.penargylborough.com"),("portland","https://portlandboroughpa.com"),
("roseto","https://www.rosetoborough.org"),("stockertown","https://stockertown.org"),("tatamy","https://www.tatamypa.com"),
("walnutport","https://walnutportpa.org"),("west-easton","https://westeaston.gov"),("wind-gap","https://www.windgap-pa.gov"),
("bethlehem-twp","https://www.bethlehemtownship.org"),("east-allen","https://www.eatwp.org"),("hanover-northampton","https://www.hanovertwp-nc.org"),
("palmer","https://www.palmertwp.com"),("upper-mount-bethel","https://www.umbt.org"),("williams","https://www.williamstwp.org")]
CMS = {"civicplus": r"civicplus|/AgendaCenter|/DocumentCenter", "revize": r"revize", "granicus": r"granicus", "civicclerk": r"civicclerk",
       "ecode360": r"ecode360", "municode": r"municode|meetings\.municode", "icompass": r"icompass", "diligent": r"diligent|boardbook",
       "boarddocs": r"boarddocs", "wordpress": r"wp-content", "squarespace": r"squarespace", "wix": r"wix\.com|wixstatic", "govoffice": r"govoffice",
       "cloudflare-challenge": r"cf-challenge|Just a moment|challenge-platform", "edl": r"egovlink|e-gov link"}
s = requests.Session(); s.headers["User-Agent"] = UA
for key, url in T:
    out = {"key": key}
    try:
        rb = s.get(urljoin(url, "/robots.txt"), timeout=20)
        rp = robotparser.RobotFileParser(); rp.parse(rb.text.splitlines() if rb.ok else [])
        out["robots_ok"] = rp.can_fetch(UA, url + "/") if rb.ok else "no robots"
        r = s.get(url, timeout=25)
        out["status"] = r.status_code; out["final"] = urlparse(r.url).netloc
        h = r.text
        out["cms"] = [k for k, rx in CMS.items() if re.search(rx, h, re.I)]
        links = re.findall(r'href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', h, re.I | re.S)
        ag = [(urljoin(r.url, u), re.sub(r"<[^>]+>|\s+", " ", t).strip()[:40]) for u, t in links
              if re.search(r"agenda|minute|meeting|planning|zoning|board", u + " " + t, re.I)]
        out["agenda_links"] = len(ag)
        out["sample"] = [a for a in dict(ag).items()][:4]
        # follow the first agenda/meeting page and count PDFs
        page = next((u for u, t in ag if re.search(r"agenda|minute|planning", u + t, re.I) and urlparse(u).netloc.endswith(urlparse(r.url).netloc.replace("www.", ""))), None)
        if page:
            p2 = s.get(page, timeout=25)
            out["page"] = page; out["page_status"] = p2.status_code
            out["pdfs_on_page"] = len(set(re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', p2.text, re.I)))
            out["page_cms"] = [k for k, rx in CMS.items() if re.search(rx, p2.text, re.I)]
    except Exception as e:
        out["error"] = type(e).__name__ + ": " + str(e)[:120]
    print("T", out)
