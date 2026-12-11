import sys, re
sys.path.insert(0, "collectors")
import civicplus as cp
keys = "catasauqua ferguson-centre manheim-lancaster marshall-allegheny moon-allegheny pennsburg-montgomery peters-washington richland-allegheny upper-darby-delaware west-brandywine-chester upper-uwchlan-chester".split()
for m in cp.MUNICIPALITIES:
    if m["key"] not in keys: continue
    try:
        s = cp.PoliteSession(m["base"]); r = s.get(m["base"] + "/AgendaCenter"); t = r.text
    except Exception as e:
        print("X", m["key"], str(e)[:150]); continue
    cats = re.findall(r'<h2[^>]*>(.*?)</h2>', t, re.S)
    print("K", m["key"], r.status_code, r.url, len(t), "rows", t.count("catAgendaRow"), "viewfile", t.count("ViewFile"),
          "incap" if re.search(r"incapsula|_Incapsula|cf-chl|challenge", t, re.I) else "",
          "| h2:", [re.sub(r"<[^>]+>|\s+", " ", c).strip()[:30] for c in cats][:8])
    yrs = sorted(set(re.findall(r"UpdateCategoryList|changeYear\((\d{4})", t)))[:5]
    print("   js:", yrs, re.findall(r'(/AgendaCenter/[A-Za-z]+[^"\']{0,40})', t)[:6])
