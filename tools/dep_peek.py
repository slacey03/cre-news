"""Probe: are the junk examples gone from NewsTracker? (read-only)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for q in ["%lettuce%", "%Rain coming to the Lehigh Valley%", "%Christmas Cantata%", "%WWE event%", "%Neshaminy Mall%", "%Dave's Hot Chicken%"]:
    print("T", q, c.execute("select count(*) from news_articles where data->>'title' ilike %s", (q,)).fetchone()[0])
print("T total stories now:", c.execute("select count(*) from news_articles").fetchone()[0])
