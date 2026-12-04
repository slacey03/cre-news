"""Read-only: where Muhlenberg's 'Agendas & Minutes Portal' leads, and whether its rules allow us."""
import requests, re, urllib.robotparser as rp
from urllib.parse import urljoin, urlparse
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
r = requests.get("https://www.muhlenbergtwp.com/446/Agendas-Minutes-Portal", headers={"User-Agent": UA}, timeout=40)
print("PAGE", r.status_code, r.url)
hrefs = [urljoin(r.url, h) for h in re.findall(r'href="([^"#]+)"', r.text)]
ext = sorted({h for h in hrefs if "muhlenbergtwp.com" not in urlparse(h).netloc and urlparse(h).scheme.startswith("http")})
print("EXTERNAL", [h for h in ext if not re.search(r"facebook|twitter|instagram|youtube|civicplus|google|linkedin|nextdoor", h)][:15])
for h in re.findall(r'(?:iframe|frame)[^>]+src="([^"]+)"', r.text)[:5]: print("IFRAME", h)
for host in {urlparse(h).scheme + "://" + urlparse(h).netloc for h in ext if re.search(r"portal|agenda|meeting|minutes|civicclerk|granicus|boarddocs|escribe|municode|ecode|laserfiche|weblink", h, re.I)}:
    t = requests.get(host + "/robots.txt", headers={"User-Agent": UA}, timeout=30)
    p = rp.RobotFileParser(); p.parse(t.text.splitlines())
    print("ROBOTS", host, t.status_code, "allowed:", p.can_fetch(UA, host + "/"), "|", t.text[:200].replace("\n", " ¶ "))
txt = re.sub(r"<[^>]+>", " ", r.text); i = txt.find("Portal")
print("TEXT", re.sub(r"\s+", " ", txt[i:i + 700]))
