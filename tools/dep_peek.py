import sys, re, time
sys.path.insert(0, "collectors")
import civicplus as cp
from urllib.parse import urljoin
pages = {"catasauqua": "/165/Agendas-Minutes", "upper-darby-delaware": "/476/Agendas-Minutes", "moon-allegheny": "/129",
         "west-brandywine-chester": "/", "manheim-lancaster": "/", "peters-washington": "/", "ferguson-centre": "/",
         "richland-allegheny": "/", "marshall-allegheny": "/", "pennsburg-montgomery": "/"}
DOCRX = re.compile(r"DocumentCenter/View/\d+|\.pdf|Archive\.aspx\?ADID=\d+|/AgendaCenter/ViewFile", re.I)
for m in cp.MUNICIPALITIES:
    if m["key"] not in pages: continue
    b = m["base"]; u = b + pages[m["key"]]
    try:
        s = cp.PoliteSession(b); p = s.get(u).text
    except Exception as e:
        print("K", m["key"], "EXC", str(e)[:100]); time.sleep(5); continue
    links = [(urljoin(u, h), re.sub(r"<[^>]+>|\s+", " ", t).strip()[:45]) for h, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', p, re.S)]
    docs = [l for l in links if DOCRX.search(l[0])]
    rel = [l for l in links if re.search(r"agenda|minute|planning|zoning|supervisor|council|commission", l[1] + l[0], re.I) and not DOCRX.search(l[0])]
    print("K", m["key"], u, "docs", len(docs), docs[:4])
    print("   R", list(dict.fromkeys(rel))[:14])
    time.sleep(3)
