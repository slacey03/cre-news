import sys, re, time, json
sys.path.insert(0, "collectors")
import civicplus as cp
H = {"Content-Type": "application/json; charset=utf-8", "X-Requested-With": "XMLHttpRequest"}
def post(s, u, d):
    time.sleep(s.delay); return s.s.post(u, data=json.dumps(d), headers=H, timeout=60)
b = "https://www.twp.marshall.pa.us"; s = cp.PoliteSession(b)
def tree(f): return post(s, f"{b}/admin/DocumentCenter/Home/_AjaxLoadingReact?type=0", {"value": f, "expandTree": False, "loadSource": 7, "selectedFolder": f}).json()["Data"]
def docs(f): return post(s, f"{b}/Admin/DocumentCenter/Home/Document_AjaxBinding?renderMode=0&loadSource=7", {"folderId": int(f), "getDocuments": 1, "imageRepo": False, "renderMode": 0, "loadSource": 7, "requestingModuleID": 75, "searchString": "", "pageNumber": 1, "rowsPerPage": 100, "sortColumn": "DisplayName", "sortOrder": 0}).json()
for top in ["65", "24"]:
    t = tree(top); print("T", top, [(x["Value"], x["Text"], x["LoadOnDemand"]) for x in t])
    cur = [x for x in t if "2026" in x["Text"]] or t[-1:]
    for x in cur[:1]:
        t2 = tree(x["Value"]); print("  T2", x["Text"], [(y["Value"], y["Text"]) for y in t2])
        d = docs(x["Value"]); print("  D", x["Text"], d.get("TotalCount"), json.dumps(d.get("Documents", [])[:2])[:900])
        for y in t2[:2]:
            d = docs(y["Value"]); print("  D2", y["Text"], d.get("TotalCount"), json.dumps(d.get("Documents", [])[:2])[:700])
