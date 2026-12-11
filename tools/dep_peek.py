import sys, re
sys.path.insert(0, "collectors")
import civicplus as cp
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
keys = "catasauqua ferguson-centre manheim-lancaster marshall-allegheny moon-allegheny pennsburg-montgomery peters-washington richland-allegheny upper-darby-delaware west-brandywine-chester upper-uwchlan-chester".split()
DOCRX = re.compile(r"DocumentCenter/View/\d+|\.pdf|Archive\.aspx\?ADID=\d+", re.I)
def one(m):
    out = []; b = m["base"]
    try:
        s = cp.PoliteSession(b); t = s.get(b + "/AgendaCenter").text
        out.append(f"K {m['key']} cats={len(re.findall(r'name=.chkCategoryID', t))} delay={s.delay}")
        h = s.get(b + "/").text
        cands = {}
        for href, txt in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', h, re.S):
            txt = re.sub(r"<[^>]+>|\s+", " ", txt).strip()
            if re.search(r"agenda|minute|planning commission|meetings", txt + " " + href, re.I) and "AgendaCenter" not in href:
                cands[urljoin(b, href)] = txt[:40]
        out.append("  C " + str(list(cands.items())[:12]))
        for u in [u for u in cands if u.startswith(b)][:3]:
            try:
                p = s.get(u).text
                docs = [(re.sub(r"<[^>]+>|\s+", " ", x[1]).strip()[:50], x[0][:70]) for x in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', p, re.S) if DOCRX.search(x[0])]
                out.append(f"  P {u} docs={len(docs)} {docs[:5]}")
            except Exception as e: out.append(f"  P {u} EXC {str(e)[:80]}")
    except Exception as e: out.append(f"K {m['key']} EXC {str(e)[:120]}")
    return "\n".join(out)
ms = [x for x in cp.MUNICIPALITIES if x["key"] in keys]
with ThreadPoolExecutor(11) as ex:
    for r in ex.map(one, ms): print(r)
