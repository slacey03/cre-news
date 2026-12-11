import subprocess, json, glob, collections
subprocess.run(["python", "-u", "tools/state_registry.py", "all"])
for f in sorted(glob.glob("registry/states/*.json")):
    d = json.load(open(f))
    print("FILE", f, len(d))
    odd = [m for m in d if not m["county"] or len(m["county"]) > 25 or m["type"] not in ("county", "independent city", "city", "town", "township", "borough", "village", "municipality")]
    print("   ODD", len(odd), [(m["name"], m["county"], m["type"]) for m in odd[:8]])
    print("   SAMPLE", [(m["name"], m["county"], m["type"], m["population"]) for m in d[200:205]])
