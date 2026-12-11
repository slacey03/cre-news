import sys, re, time
sys.path.insert(0, "collectors")
import civicplus as cp
from urllib.parse import urljoin
def links(u, p): return [(urljoin(u, h), re.sub(r"<[^>]+>|\s+", " ", t).strip()[:60]) for h, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', p, re.S)]
b = "https://www.manheimtownship.org"; s = cp.PoliteSession(b)
for u in [b + "/Archive.aspx", b + "/478/Planning-Zoning"]:
    p = s.get(u).text; L = links(u, p)
    print("M", u, len(p))
    for l in L:
        if re.search(r"AMID|ADID|DocumentCenter|\.pdf|tracker|subdivision|land dev|/\d{3,4}/", l[0] + l[1], re.I) and not re.search(r"facebook|twitter", l[0]): print("   ", l)
    for f in re.findall(r'<iframe[^>]+src="([^"]+)"', p): print("   IFRAME", f)
for key, path in [("catasauqua", "/165/Agendas-Minutes"), ("moon-allegheny", "/129/Agendas-Minutes"), ("upper-darby-delaware", "/476/Agendas-Minutes"),
                  ("richland-allegheny", "/129/Agendas-Minutes"), ("ferguson-centre", "/1253/Meeting-Agendas-Minutes")]:
    m = [x for x in cp.MUNICIPALITIES if x["key"] == key][0]; s2 = cp.PoliteSession(m["base"]); u = m["base"] + path
    try: p = s2.get(u).text
    except Exception as e: print("K", key, "EXC", str(e)[:90]); continue
    i = p.find('id="moduleContent"'); body = p[i:i+60000] if i > 0 else p
    print("K", key, len(p), "iframes", re.findall(r'<iframe[^>]+src="([^"]+)"', p)[:3])
    print("   ", [l for l in links(u, body) if not re.search(r"facebook|twitter|mailto|#", l[0])][:16])
