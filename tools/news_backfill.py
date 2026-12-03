"""One-time news recovery: search Google News month by month (Dec 2024 → now) on the core local outlets, and add
anything found to articles.json. Uses the tracker's own scoring and filters; keeps everything already there."""
import sys
from datetime import date
sys.path.insert(0, ".")
import scraper

SITES = {
    "wfmz.com": '(Sheetz OR Wawa OR "could be coming" OR "planning commission" OR zoning OR rezoning OR "land development" OR developer OR opens OR "new location" OR warehouse OR apartments)',
    "mcall.com": '(opens OR "new location" OR lease OR developer OR zoning OR "planning commission" OR "could be coming")',
    "lehighvalleynews.com": '(development OR commercial OR zoning OR "planning commission" OR developer OR opens)',
}
queries = []
y, m = 2024, 12
today = date.today()
while (y, m) <= (today.year, today.month):
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    for site, terms in SITES.items():
        queries.append(f"site:{site} {terms} after:{y}-{m:02d}-01 before:{ny}-{nm:02d}-01")
    y, m = ny, nm
print(f"{len(queries)} monthly searches")
scraper.RSS_FEEDS = []
scraper.GOOGLE_NEWS_QUERIES = queries
scraper.main()
