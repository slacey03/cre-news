"""Probe: run the page watcher for the new Lehigh Valley towns only (writes only to this throwaway runner)."""
import os, sys, json, collections
os.environ["LOOKBACK_DAYS"] = "200"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
import pagewatch
NEW = {"lynn","lower-milford","fountain-hill","bangor","hellertown","north-catasauqua","pen-argyl","walnutport","west-easton","williams",
       "upper-mount-bethel","glendon","portland","stockertown"}
for site in pagewatch.SITES:
    if site[0] not in NEW: continue
    try:
        pagewatch.collect(site)
    except Exception as e:
        print("T", site[0], "ERROR", type(e).__name__, str(e)[:150]); continue
    path = os.path.join(pagewatch.DATA_DIR, site[0], "documents.json")
    docs = json.load(open(path)) if os.path.exists(path) else {}
    docs = docs.values() if isinstance(docs, dict) else docs
    c = collections.Counter(f"{d.get('board')}/{d.get('kind')}" for d in docs)
    withtext = sum(1 for d in docs if (d.get("text_chars") or d.get("chars") or 0) > 200 or d.get("has_text"))
    dates = sorted(d.get("meeting_date") for d in docs if d.get("meeting_date"))
    print("T", site[0], len(list(c.elements())), dict(c), dates[:1], dates[-1:])
