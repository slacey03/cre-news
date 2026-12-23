"""Probe: North Franklin new pages; PA document volume; NY/VA state GIS retry; Upper Uwchlan archive."""
import sys, os, re, json, requests, psycopg
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
H = {"User-Agent": UA}
def links(u, rx):
    r = requests.get(u, timeout=40, headers=H); print("PAGE", u, r.status_code, len(r.text))
    s = BeautifulSoup(r.text, "html.parser")
    for a in s.find_all("a", href=True):
        t = " ".join(a.get_text(" ", strip=True).split())[:70]; h = urljoin(u, a["href"])
        if re.search(rx, h + " " + t, re.I): print("   ", t, h)
    return r
try:
    print(requests.get("https://northfranklin.org/robots.txt", timeout=30, headers=H).text[:400])
    r = requests.get("https://northfranklin.org/wp-json/wp/v2/pages?per_page=100&_fields=link,title,modified", timeout=40, headers=H)
    print("NFAPI", r.status_code)
    for p in (r.json() if r.ok else []):
        print("   ", p["modified"][:10], p["title"]["rendered"][:60], p["link"])
except Exception as e: print("NF ERR", e)
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("PADOCS", c.execute("select count(*) filter (where collected_at > now() - interval '30 days'), count(*) filter (where meeting_date > current_date - 365) from documents").fetchall())
for u in ["https://gisservices.its.ny.gov/arcgis/rest/services/NYS_Tax_Parcels_Public/MapServer?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Parcels/FeatureServer?f=json"]:
    try: r = requests.get(u, timeout=40, headers=H); print("GIS", u, r.status_code, r.text[:150].replace("\n", " "))
    except Exception as e: print("GIS ERR", u, str(e)[:150])
# Discovery: CivicPlus town sitemaps -> pages that list current land-development projects / plans
import urllib.robotparser, time
from civicplus import MUNICIPALITIES
from concurrent.futures import ThreadPoolExecutor
PLANRX = re.compile(r"land.?develop|current.?(development|project)|development.?project|plans?.?under.?review|pending.?(plan|application|development)|subdivision|proposed.?develop|active.?(plan|project)|site.?plan|sketch", re.I)
def scan(m):
    base = m["base"]; out = []
    try:
        rp = urllib.robotparser.RobotFileParser(); rp.parse(requests.get(base + "/robots.txt", timeout=20, headers=H).text.splitlines())
        u = base + "/SiteMap"
        if not rp.can_fetch(UA, u): return m["key"], ["robots"]
        r = requests.get(u, timeout=40, headers=H)
        s = BeautifulSoup(r.text, "html.parser")
        for a in s.find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split())[:80]
            if PLANRX.search(t) and not re.search(r"application|form|fee|ordinance|code|checklist|guide|permit", t, re.I):
                out.append(f"{t} | {urljoin(u, a['href'])}")
    except Exception as e: out.append("ERR " + str(e)[:80])
    return m["key"], out
with ThreadPoolExecutor(8) as ex:
    for k, out in ex.map(scan, MUNICIPALITIES):
        if out: print("SM", k); [print("    ", o) for o in sorted(set(out))[:12]]
