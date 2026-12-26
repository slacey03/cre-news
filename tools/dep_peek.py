"""Probe: test year-page fix on Whitehall, Lehighton, Macungie, Plainfield (runner-local data only)."""
import sys, os, json
sys.path.insert(0, "collectors")
os.environ.setdefault("ARCHIVE_DAYS", "5")
import pagewatch, nastudios
from civicplus import FOUND, PoliteSession, year_archive_pages
for k in ["whitehall", "lehighton-carbon"]:
    site = next(s for s in pagewatch.SITES if s[0] == k)
    u = site[3][0][0]
    print("YEARPAGES", k, year_archive_pages(PoliteSession(u).get(u).text, u))
    try: pagewatch.collect(site)
    except Exception as e: print("ERR", k, e)
    print("FOUND", k, FOUND.get(k))
for k in ["macungie", "plainfield"]:
    site = next(s for s in nastudios.SITES if s[0] == k)
    try: nastudios.collect(site)
    except Exception as e: print("ERR", k, e)
    print("FOUND", k, FOUND.get(k))
