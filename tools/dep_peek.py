import requests, re, json, time
from bs4 import BeautifulSoup
from urllib.parse import urljoin
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
C = "https://phl.carto.com/api/v2/sql"
def q(sql):
    r = S.get(C, params={"q": sql}, timeout=60); return r.json()
try:
    j = q("select * from appeals order by scheduleddate desc nulls last limit 2")
    print("APPEALS fields", list(j.get("fields", {}).keys()) if j.get("fields") else j)
    for row in j.get("rows", []): print("  ROW", {k: (str(v)[:80]) for k, v in row.items() if k not in ("the_geom", "the_geom_webmercator")})
    print("APPEALS 12mo", q("select count(*) n, count(distinct address) a from appeals where scheduleddate >= now() - interval '365 days'").get("rows"))
    print("APPEALS by type", q("select appealtype, count(*) from appeals where scheduleddate >= now() - interval '365 days' group by 1 order by 2 desc limit 12").get("rows"))
    print("APPEALS by decision", q("select decision, count(*) from appeals where scheduleddate >= now() - interval '365 days' group by 1 order by 2 desc limit 10").get("rows"))
except Exception as e:
    print("APPEALS ERR", e)
try:
    j = q("select * from permits where permitissuedate >= now() - interval '30 days' and typeofwork ilike '%zon%' limit 1")
    print("PERMITS fields", list(j.get("fields", {}).keys()) if j.get("fields") else j)
    print("ZONING PERMITS 12mo", q("select typeofwork, count(*) from permits where permitissuedate >= now() - interval '365 days' and permitdescription ilike '%zoning%' group by 1 order by 2 desc limit 8").get("rows"))
except Exception as e:
    print("PERMITS ERR", e)
for u in ["https://www.phila.gov/robots.txt"]:
    r = S.get(u, timeout=30); print("ROBOTS", r.status_code, r.text[:600].replace("\n", " | "))
for u in ["https://www.phila.gov/departments/philadelphia-city-planning-commission/civic-design-review/",
          "https://www.phila.gov/departments/philadelphia-city-planning-commission/about/public-meetings/"]:
    try:
        time.sleep(4); r = S.get(u, timeout=40); soup = BeautifulSoup(r.text, "html.parser")
        links = [(urljoin(u, a["href"]), a.get_text(" ", strip=True)[:60]) for a in soup.find_all("a", href=True)]
        docs = [l for l in links if re.search(r"\.pdf|cdr|civic-design|agenda|packet|application", l[0] + l[1], re.I)]
        print("PAGE", u, r.status_code, len(r.text), "docs", len(docs))
        for l in docs[:30]: print("   ", l[0][:140], "|", l[1])
    except Exception as e:
        print("PAGE", u, "ERR", e)
