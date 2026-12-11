import sys, re, time
sys.path.insert(0, "collectors")
import civicplus as cp
for key in ["moon-allegheny", "peters-washington"]:
    m = [x for x in cp.MUNICIPALITIES if x["key"] == key][0]; b = m["base"]
    s = cp.PoliteSession(b); t = s.get(b + "/AgendaCenter").text
    ids = re.findall(r'id="section(\d+)"', t); print("K", key, "sections", ids, "cbs", re.findall(r'name="chkCategoryID" value="(\d+)"', t))
    i = t.find('id="section'); print("  CTX", re.sub(r"\s+", " ", t[i-1500:i+600]))
    cid = (ids or re.findall(r'name="chkCategoryID" value="(\d+)"', t) or ["1"])[0]
    time.sleep(s.delay)
    r = s.s.post(b + "/AgendaCenter/UpdateCategoryList", data={"year": 2026, "catID": cid}, timeout=60)
    print("  POST", cid, r.status_code, len(r.text), "rows", r.text.count("catAgendaRow"), "vf", r.text.count("ViewFile"))
    print("  RESP", re.sub(r"\s+", " ", r.text[:2500]))
