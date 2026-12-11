import sys, re, time, json
sys.path.insert(0, "collectors")
import civicplus as cp
H = {"Content-Type": "application/json; charset=utf-8", "X-Requested-With": "XMLHttpRequest"}
def post(s, u, d):
    time.sleep(s.delay); r = s.s.post(u, data=json.dumps(d), headers=H, timeout=60); return r
for b, fid in [("https://www.twp.ferguson.pa.us", 338), ("https://www.twp.marshall.pa.us", 23)]:
    s = cp.PoliteSession(b)
    r = post(s, f"{b}/admin/DocumentCenter/Home/_AjaxLoadingReact?type=0", {"value": fid, "expandTree": False, "loadSource": 7, "selectedFolder": fid})
    print("TREE", b, fid, r.status_code, r.text[:1200])
    try:
        data = r.json(); items = data if isinstance(data, list) else data.get("Data") or data.get("items") or data
    except Exception: items = []
    sub = [(x.get("Value"), x.get("Text")) for x in (items if isinstance(items, list) else [])]
    print("SUB", sub[:20])
    for f in [fid] + [v for v, t in sub if t and re.search(r"2026|agenda", t, re.I)][:2]:
        r = post(s, f"{b}/Admin/DocumentCenter/Home/Document_AjaxBinding?renderMode=0&loadSource=7",
                 {"folderId": int(f), "getDocuments": 1, "imageRepo": False, "renderMode": 0, "loadSource": 7, "requestingModuleID": 75,
                  "searchString": "", "pageNumber": 1, "rowsPerPage": 50, "sortColumn": "DisplayName", "sortOrder": 0})
        print("DOCS", f, r.status_code, r.text[:900])
