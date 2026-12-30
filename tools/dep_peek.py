"""Probe: find moved minutes pages."""
import os, re, requests, psycopg
from bs4 import BeautifulSoup
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0)"
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
for r in c.execute("""select date_trunc('month', submitted_at)::date, count(*), sum(input_tokens), sum(output_tokens), round(sum(cost)::numeric,2) from extract_batches group by 1 order by 1""").fetchall(): print("COST", r)
for r in c.execute("""select date_trunc('month', extracted_at)::date, count(*) from documents where extracted_at is not null group by 1 order by 1""").fetchall(): print("EXDOCS", r)
def links(url, pat):
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
        print("GET", url, r.status_code, r.url, len(r.text))
        s = BeautifulSoup(r.text, "html.parser")
        seen = set()
        for a in s.find_all("a", href=True):
            t = (a.get_text(" ", strip=True) + " " + a["href"])
            if re.search(pat, t, re.I) and a["href"] not in seen:
                seen.add(a["href"]); print("  A", a.get_text(" ", strip=True)[:70], "|", a["href"][:160])
    except Exception as e:
        print("GET", url, "ERR", str(e)[:200])
print("ROBOTS", requests.get("https://altoonapa.gov/robots.txt", headers={"User-Agent": UA}, timeout=30).text[:400])
links("https://altoonapa.gov/city-council/", r"minute|agenda|planning|\.pdf")
links("https://altoonapa.gov/planning-development/", r"minute|agenda|planning commission|\.pdf")
links("http://northfranklin.org/contact-north-franklin/meetings/", r"minute|agenda|20\d\d|\.pdf")
links("https://www.cityofarnoldpa.org/agenda-and-meeting-minutes", r"minute|agenda|\.pdf")
links("https://www.dicksoncityborough.org/en-US", r"minute|agenda|\.pdf|meeting")
