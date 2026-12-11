import requests, re
from bs4 import BeautifulSoup
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
PAGES = ["List_of_municipalities_in_Delaware", "List_of_counties_in_Delaware", "List_of_municipalities_in_New_Jersey", "List_of_counties_in_New_Jersey",
 "List_of_cities_in_New_York", "List_of_towns_in_New_York", "List_of_villages_in_New_York", "List_of_counties_in_New_York",
 "List_of_municipalities_in_Ohio", "List_of_townships_in_Ohio", "List_of_counties_in_Ohio",
 "List_of_towns_in_Virginia", "List_of_cities_in_Virginia", "List_of_counties_in_Virginia",
 "List_of_municipalities_in_West_Virginia", "List_of_counties_in_West_Virginia"]
for p in PAGES:
    try:
        j = requests.get("https://en.wikipedia.org/w/api.php", params={"action": "parse", "page": p, "prop": "text", "format": "json", "formatversion": 2, "redirects": 1}, headers={"User-Agent": UA}, timeout=60).json()
        if "error" in j: print("PAGE", p, "ERR", j["error"].get("info")); continue
        soup = BeautifulSoup(j["parse"]["text"], "html.parser")
        tabs = soup.select("table.wikitable")
        print("PAGE", p, "title", j["parse"]["title"], "tables", len(tabs))
        for t in tabs[:6]:
            rows = t.select("tr")
            heads = [th.get_text(" ", strip=True)[:25] for th in rows[0].find_all(["th", "td"])] if rows else []
            first = [c.get_text(" ", strip=True)[:22] for c in rows[1].find_all(["th", "td"])] if len(rows) > 1 else []
            second = [c.get_text(" ", strip=True)[:22] for c in rows[2].find_all(["th", "td"])] if len(rows) > 2 else []
            print("   TAB rows", len(rows), "| H", heads[:9], "| R1", first[:9], "| R2", second[:6])
    except Exception as e:
        print("PAGE", p, "EXC", str(e)[:100])
