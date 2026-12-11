import sys, re, time, json
sys.path.insert(0, "collectors")
import civicplus as cp
b = "https://www.twp.ferguson.pa.us"; s = cp.PoliteSession(b)
js = s.get(b + "/Areas/DocumentCenter/Assets/Scripts/docCenterFrontendAndRelatedBidAndJobsApp.react.js").text
for kw in ["_AjaxLoadingReact?type=0", "getFolderUrl", "getTreeUrl", "Document_AjaxBinding?renderMode"]:
    for mm in list(re.finditer(re.escape(kw), js))[:2]:
        i = mm.start(); print("CTX", kw, re.sub(r"\s+", " ", js[i-700:i+250])); print()
for v in ["getFolderUrl(", "getUrl(", "loadSource.Frontend"]:
    for mm in list(re.finditer(re.escape(v), js))[:4]:
        i = mm.start(); print("USE", v, re.sub(r"\s+", " ", js[i-250:i+250])); print()
