import sys
sys.path.insert(0, "collectors")
import pagewatch as pw
site = [s for s in pw.SITES if s[0] == "marshall-allegheny"][0]
print("NEW", pw.collect(site))
import json; d = json.load(open("data/marshall-allegheny/documents.json"))
for k, v in sorted(d.items(), key=lambda x: x[1]["meeting_date"])[-8:]: print("DOC", k, v["meeting_date"], v["board"], v["kind"], v.get("pages"), v["title"][:60])
