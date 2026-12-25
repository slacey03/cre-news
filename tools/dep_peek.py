"""Probe: Upper Allen development projects page + NY/VA parcel servers (read only)."""
import re, sys, requests
sys.path.insert(0, "collectors")
from civicplus import PoliteSession, UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
page = "https://www.uatwp.org/departments/community_development/development_projects.php"
s = PoliteSession("https://www.uatwp.org"); r = s.get(page)
print("ROBOTS", s.rp.can_fetch(UA, page))
soup = BeautifulSoup(r.text, "html.parser")
main = soup.find("main") or soup.find(id=re.compile("content", re.I)) or soup
print("TEXT", main.get_text(" ", strip=True)[:2500])
for a in main.find_all("a", href=True):
    row = a.find_parent(["li", "tr", "p"])
    print("A", repr(a.get_text(" ", strip=True)[:70]), urljoin(page, a["href"])[:150], "|", (row.get_text(" ", strip=True)[:100] if row else ""))
for u in ["https://gisservices.its.ny.gov/arcgis/rest/services/NYS_Tax_Parcels_Public/MapServer?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Parcels/FeatureServer?f=json"]:
    try:
        x = requests.get(u, headers={"User-Agent": UA}, timeout=40); print("GIS", u.split("/")[2], x.status_code, x.text[:200].replace("\n", " "))
    except Exception as e: print("GIS", u.split("/")[2], "ERR", str(e)[:160])
