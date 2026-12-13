"""Probe: run the real pagewatch collector for Middletown Township (Bucks) only. Read-only (nothing committed)."""
import json, os, subprocess, sys
r = subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "middletown-bucks"], env=dict(os.environ, SHARD="", SHARDS=""), capture_output=True, text=True)
print(r.stdout[-6000:]); print("ERR", r.stderr[-3000:])
p = "data/middletown-bucks/documents.json"
if os.path.exists(p):
    d = json.load(open(p)); v = list(d.values()) if isinstance(d, dict) else d
    print("saved", len(v))
    for x in sorted(v, key=lambda x: x.get("meeting_date") or ""):
        print(" ", x.get("meeting_date"), x.get("board"), x.get("kind"), x.get("pages"), (x.get("title") or "")[:50], x.get("url", "")[-70:])
print(open("data/middletown-bucks/health.json").read()[-300:] if os.path.exists("data/middletown-bucks/health.json") else "no health")
