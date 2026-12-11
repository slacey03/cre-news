"""
Town list for a state ZoningTrack is preparing to cover (staged: nothing here is used by the live Pennsylvania site).
Every county and every municipality that can approve development, from Wikipedia's state lists, with the link to each
place's article (registry/detect.py reads the official website from it).

  python tools/state_registry.py nj        # -> registry/states/nj.json
  python tools/state_registry.py all

Kept in registry/states/ on purpose: live code reads registry/*.json, which does not include this folder.
"""
import json, os, re, sys
import requests
from bs4 import BeautifulSoup

UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
OUT = os.path.join(os.path.dirname(__file__), "..", "registry", "states")

# state: (name, [(page, default type, skip-table regex)], counties page)
STATES = {
    "de": ("Delaware", [("List_of_municipalities_in_Delaware", None, None)], "List_of_counties_in_Delaware"),
    "nj": ("New Jersey", [("List_of_municipalities_in_New_Jersey", None, None)], "List_of_counties_in_New_Jersey"),
    "ny": ("New York", [("List_of_municipalities_in_New_York", None, r"end date|successor"),
                        ("List_of_towns_in_New_York", "town", None)], "List_of_counties_in_New_York"),
    "oh": ("Ohio", [("List_of_municipalities_in_Ohio", None, None),
                    ("List_of_townships_in_Ohio", "township", None)], "List_of_counties_in_Ohio"),
    "va": ("Virginia", [("List_of_towns_in_Virginia", "town", None)], "List_of_cities_and_counties_in_Virginia"),
    "wv": ("West Virginia", [("List_of_municipalities_in_West_Virginia", None, None)], "List_of_counties_in_West_Virginia"),
}

slug = lambda s: re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
clean = lambda s: re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]|[†‡§*^#]+", "", s or "")).strip()


def page(title):
    j = requests.get("https://en.wikipedia.org/w/api.php", params={"action": "parse", "page": title, "prop": "text",
                     "format": "json", "formatversion": 2, "redirects": 1}, headers={"User-Agent": UA}, timeout=90).json()
    return BeautifulSoup(j["parse"]["text"], "html.parser")


def col(heads, rx):
    for i, h in enumerate(heads):
        if re.search(rx, h, re.I):
            return i
    return None


def tables(soup, skip=None):
    for t in soup.select("table.wikitable"):
        rows = t.select("tr")
        if not rows:
            continue
        heads = []   # a header spanning two columns (Land: sq mi | km2) counts twice, so cells line up
        for c in rows[0].find_all(["th", "td"]):
            heads += [clean(c.get_text(" ", strip=True))] * int(re.sub(r"\D", "", c.get("colspan", "1")) or 1)
        if skip and any(re.search(skip, h, re.I) for h in heads):
            continue
        yield heads, rows[1:]


def cells(tr):
    return tr.find_all(["th", "td"])


def num(s):
    s = re.sub(r"\[[^\]]*\]", "", s or "")
    m = re.search(r"\d[\d,]*", s)
    return int(m.group(0).replace(",", "")) if m else 0


def link(td):
    a = td.find("a", href=re.compile(r"^/wiki/[^:]+$")) if td else None
    return "https://en.wikipedia.org" + a["href"] if a else ""


def county_name(s):
    s = re.sub(r"\([^)]*\)", "", clean(s))
    s = re.split(r"\d|°|,| and |/|;", s)[0]
    return re.sub(r"\s+County$", "", s).strip()


def build(st):
    state, pages, cpage = STATES[st]
    out, seen = [], set()

    def add(name, typ, county, pop, href, independent=False):
        base = re.sub(rf"\s+({typ})$", "", name, flags=re.I) if typ else name
        key = f"{slug(base)}-{slug(typ)}-{slug(county)}-{st}"
        if not base or key in seen:
            return
        seen.add(key)
        disp = f"{base} County" if typ == "county" else (f"City of {base}" if typ in ("city", "independent city") else f"{base} {typ.title()}")
        out.append(dict(key=key, name=disp, county=county, type=typ, population=pop, urls=[], wiki_href=href,
                        state=st.upper(), state_name=state, independent=independent, staged=True))

    # counties (and Virginia's independent cities, which act as their own county)
    soup = page(cpage)
    for heads, rows in tables(soup):
        ci = col(heads, r"^(county|city)$")
        if ci is None or col(heads, r"fips") is None:
            continue
        is_city = re.search(r"^city$", heads[ci], re.I)
        pi = col(heads, r"pop")
        for tr in rows:
            c = cells(tr)
            if len(c) <= ci:
                continue
            nm = re.sub(r"\s+County$", "", clean(c[ci].get_text(" ", strip=True)))
            if not nm or re.search(r"total|^county$", nm, re.I):
                continue
            pop = num(c[pi].get_text(" ", strip=True)) if pi is not None and len(c) > pi else 0
            if is_city:
                add(nm, "independent city", nm, pop, link(c[ci]), independent=True)
            else:
                add(nm, "county", nm, pop, link(c[ci]))

    for title, dtype, skip in pages:
        soup = page(title)
        for heads, rows in tables(soup, skip):
            ni = col(heads, r"^(name|municipalit\w*|town|township|city|village)$")
            ci = col(heads, r"count")
            if ni is None or ci is None:
                continue
            ti, pi = col(heads, r"^(type|class)$"), col(heads, r"pop|estimate|census")
            di = col(heads, r"defunct")
            for tr in rows:
                c = cells(tr)
                if len(c) <= max(ni, ci):
                    continue
                nm = clean(c[ni].get_text(" ", strip=True))
                if not nm or re.search(r"sq ?mi|km|^name$|^total|—", nm, re.I) or re.fullmatch(r"[\d.,]+", nm) or nm == state:
                    continue
                if di is not None and len(c) > di and clean(c[di].get_text(" ", strip=True)):
                    continue   # defunct township
                typ = (clean(c[ti].get_text(" ", strip=True)).lower() if ti is not None and len(c) > ti else "") or dtype or "municipality"
                typ = {"coterminous": "town/village", "consolidated": "city"}.get(typ.split()[0], typ) if typ else typ
                typ = re.sub(r"\s.*$", "", typ) if typ not in ("independent city", "town/village") else typ
                county = county_name(c[ci].get_text(" ", strip=True))
                if not county or "—" in county:
                    continue
                pop = num(c[pi].get_text(" ", strip=True)) if pi is not None and len(c) > pi else 0
                add(nm, typ, county, pop, link(c[ni]))
    out.sort(key=lambda m: -(m["population"] or 0))
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, f"{st}.json"), "w"), indent=1)
    from collections import Counter
    print(f"{state}: {len(out)} places  " + ", ".join(f"{k} {n}" for k, n in Counter(m['type'] for m in out).most_common()))
    for m in out[:5]:
        print(f"   {m['population']:>9,}  {m['name']}, {m['county']}  [{m['key']}]")
    nolink = sum(1 for m in out if not m["wiki_href"])
    print(f"   without a Wikipedia link: {nolink}")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for st in (STATES if which == "all" else [which]):
        build(st)
