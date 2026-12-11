import sys, re
sys.path.insert(0, "collectors")
import civicplus as cp
for key in ["peters-washington", "moon-allegheny"]:
    m = [x for x in cp.MUNICIPALITIES if x["key"] == key][0]; b = m["base"]
    s = cp.PoliteSession(b); t = s.get(b + "/AgendaCenter").text
    print("K", key, "robots:", s.s.get(b + "/robots.txt").text[:400].replace("\n", " | "))
    for x in re.findall(r'<input[^>]+(?:chkCategoryID|CategoryID)[^>]*>', t)[:20]: print("  IN", x[:160])
    for x in re.findall(r'<[^>]+id="(?:cat|category-panel-)\d+"[^>]*>', t)[:20]: print("  ID", x[:160])
    i = t.find("UpdateCategoryList"); print("  CTX", re.sub(r"\s+", " ", t[i-600:i+500]))
    for u in [f"{b}/AgendaCenter/UpdateCategoryList?year=2026&catID=&startDate=&endDate=&term=&prevVersionScreen=false",
              f"{b}/AgendaCenter/Search/?term=&CIDs=all&startDate=06/01/2026&endDate=12/31/2026&dateRange=&dateSelector="]:
        try:
            r = s.get(u); print("  U", u[len(b):len(b)+60], r.status_code, len(r.text), "rows", r.text.count("catAgendaRow"), "vf", r.text.count("ViewFile"),
                                 "parsed", len(cp.parse_agenda_center(r.text, b)))
        except Exception as e: print("  U", u[len(b):len(b)+60], "EXC", str(e)[:120])
