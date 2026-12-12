"""Probe: try candidate NewsTracker searches and feeds; count stories that pass the filters and are new (nothing saved)."""
import subprocess, sys as _s; subprocess.run([_s.executable, "-m", "pip", "install", "-q", "feedparser", "python-dateutil", "requests"], check=False)
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(__file__))
from urllib.parse import quote_plus
from concurrent.futures import ThreadPoolExecutor
import scraper as S
from db import connect
have = {r[0] for r in connect().execute("select id from news_articles")}
DEV = '(developer OR "mixed-use" OR "plans filed" OR zoning OR "breaks ground" OR apartments OR warehouse OR "shopping center" OR "coming soon" OR "new location")'
OUTLETS = ["phillyyimby.com", "bizjournals.com/philadelphia", "inquirer.com", "whyy.org", "phillymag.com", "hiddencityphila.org",
  "delcotimes.com", "montgomerynews.com", "timesherald.com", "pottsmerc.com", "dailylocal.com", "readingeagle.com", "lancasteronline.com",
  "ydr.com", "pennlive.com", "cumberlink.com", "lehighvalleylive.com", "wgal.com", "abc27.com", "fox43.com", "wnep.com", "pahomepage.com",
  "wtae.com", "wpxi.com", "wjactv.com", "erienewsnow.com", "patch.com", "timesleader.com", "6abc.com", "nbcphiladelphia.com", "pittsburghmagazine.com"]
CITIES = ["Philadelphia", "Pittsburgh", "Harrisburg", "Scranton", "Wilkes-Barre", "Hazleton", "Reading", "Lancaster", "York", "Erie",
  "State College", "Altoona", "Johnstown", "Williamsport", "King of Prussia", "Exton", "West Chester", "Doylestown", "Norristown",
  "Media", "Stroudsburg", "Pottsville", "Chambersburg", "Gettysburg", "Cranberry Township", "Monroeville", "Greensburg",
  "Mechanicsburg", "Hershey", "Lebanon", "Butler", "Bensalem", "Conshohocken", "Plymouth Meeting", "Malvern"]
tasks = [(f"site:{o}", f'site:{o} {DEV}') for o in OUTLETS] + [(f"city:{c}", f'"{c}" PA {DEV}') for c in CITIES]
urls = [(n, f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-US&gl=US&ceid=US:en") for n, q in tasks]
urls += [("rss:phillyyimby", "https://phillyyimby.com/feed/"), ("rss:nextpittsburgh", "https://nextpittsburgh.com/feed/"),
         ("rss:whyy", "https://whyy.org/feed/"), ("rss:lancasteronline-biz", "https://lancasteronline.com/search/?f=rss&t=article&c=news/local/business*&l=50&s=start_time&sd=desc")]
res = {}
def run(nu):
    n, u = nu
    return n, S.fetch_feed(n, u)
with ThreadPoolExecutor(6) as ex:
    for n, (name, entries, err) in ex.map(run, urls):
        kept, new, counties = 0, 0, collections.Counter()
        for e in entries or []:
            a = S.parse_entry(name, e)
            if not a["title"]: continue
            g, t, _ = S.article_score(a["title"], a["summary"])
            if not g or t < 3: continue
            kept += 1
            if a["id"] not in have:
                new += 1; S.tag_place(a); counties.update(a.get("counties") or ["(statewide)"])
        res[n] = (len(entries or []), kept, new, err, counties.most_common(4))
for n, (got, kept, new, err, cs) in sorted(res.items(), key=lambda x: -x[1][2]):
    print(f"T {n:32s} found {got:3d} pass {kept:3d} NEW {new:3d} {('ERR ' + str(err)[:40]) if err else ''} {cs}")
tot = collections.Counter()
print("T total new (with overlap):", sum(v[2] for v in res.values()))
