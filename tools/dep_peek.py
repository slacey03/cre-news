import sys, re
sys.path.insert(0, "collectors")
import civicplus as cp
from urllib.parse import urljoin
for b, ids in [("https://www.twp.ferguson.pa.us", [338, 301]), ("https://www.twp.marshall.pa.us", [23])]:
    s = cp.PoliteSession(b)
    print("ROBOTS", b, s.rp.can_fetch(cp.UA, b + "/DocumentCenter/Index/1"), s.rp.can_fetch(cp.UA, b + "/Admin/DocumentCenter/Home/Document_AjaxBinding"))
    for i in ids:
        u = f"{b}/DocumentCenter/Index/{i}"; p = s.get(u).text
        v = re.findall(r'href="([^"]*DocumentCenter/View/\d+[^"]*)"[^>]*>(.*?)</a>', p, re.S)
        print("F", u, len(p), "view", len(v), [(a[:70], re.sub(r'<[^>]+>|\s+', ' ', t).strip()[:40]) for a, t in v[:5]])
        print("   sub", re.findall(r'DocumentCenter/Index/\d+', p)[:10], "ajax", re.findall(r'(/[A-Za-z/]*DocumentCenter/[A-Za-z/]*Ajax[A-Za-z_/]*)', p)[:3])
        j = p.find("folderId"); print("   ctx", re.sub(r"\s+", " ", p[j-200:j+400]) if j > 0 else "")
