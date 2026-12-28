"""Probe: test Pittsburgh Planning Commission entry only."""
import sys, os
sys.path.insert(0, "collectors")
os.environ.setdefault("LOOKBACK_DAYS", "190")
import pagewatch
site = next(x for x in pagewatch.SITES if x[0] == "pittsburgh-allegheny")
site = (site[0], site[1], site[2], [p for p in site[3] if p[1] == "Planning Commission"])
print("PAGES", site[3])
print("SAVED", pagewatch.collect(site))
