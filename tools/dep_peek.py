import subprocess, sys, json, glob, os
r = subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "pittsburgh-allegheny"], capture_output=True, text=True, timeout=3000)
print("OUT", r.stdout[-3000:], r.stderr[-1500:])
f = "data/pittsburgh-allegheny/documents.json"
if os.path.exists(f):
    d = json.load(open(f)); print("DOCS", len(d))
    from collections import Counter
    print("BOARDS", Counter(v.get("board") for v in d.values()), "KINDS", Counter(v.get("kind") for v in d.values()))
    for v in sorted(d.values(), key=lambda v: v.get("meeting_date") or "")[-6:]: print("  ", v.get("meeting_date"), v.get("board"), v.get("title", "")[:60], v.get("pages"))
