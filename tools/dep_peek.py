import sys, re, time, json
sys.path.insert(0, "collectors")
import civicplus as cp
b = "https://www.twp.ferguson.pa.us"; s = cp.PoliteSession(b)
js = s.get(b + "/Areas/DocumentCenter/Assets/Scripts/docCenterFrontendAndRelatedBidAndJobsApp.react.js").text
print("JS", len(js))
for x in sorted(set(re.findall(r'["\'`](/?(?:api|Admin|DocumentCenter)/[A-Za-z0-9_/\-\.?=&${}]+)["\'`]', js)))[:60]: print("  E", x)
for kw in ["AjaxBinding", "GetDocuments", "getDocuments", "folderId:"]:
    i = js.find(kw)
    if i > 0: print("  CTX", kw, re.sub(r"\s+", " ", js[i-300:i+300]))
time.sleep(6)
r = s.s.post(b + "/Admin/DocumentCenter/Home/Document_AjaxBinding?renderMode=0&loadSource=7",
             data={"folderId": 338, "getDocuments": 1, "imageRepo": "false", "renderMode": 0, "loadSource": 7, "requestingModuleID": 75,
                   "searchString": "", "pageNumber": 1, "rowsPerPage": 50, "sortColumn": "DisplayName", "sortOrder": 0}, timeout=60)
print("POST", r.status_code, r.headers.get("content-type"), r.text[:1500])
