"""Probe: towns that dropped to 0."""
import sys, re
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
urls = ["https://www.whitehalltownship.org/boc-minutes", "https://www.lehightonborough.org/council-minutes",
        "https://www.macungie.pa.us/", "https://plainfieldtownship.org/", "https://northfranklin.org/",
        "https://northfranklin.org/meeting-minutes/", "https://www.whitehalltownship.org/", "https://www.lehightonborough.org/",
        "https://www.catasauqua.org/AgendaCenter", "https://www.upperuwchlan-pa.gov/AgendaCenter", "https://www.pennsburg.us/AgendaCenter"]
for u in urls:
    try:
        r = PoliteSession(u).get(u)
        t = r.text
        m = re.search(r"<title>(.*?)</title>", t, re.S)
        links = re.findall(r'href="([^"]+)"', t)
        pdf = [l for l in links if re.search(r"\.pdf|DocumentCenter|ViewFile|drive\.google|minutes", l, re.I)]
        print("U", u, r.status_code, len(t), (m.group(1).strip()[:60] if m else ""), "links", len(links), "docs", len(pdf))
        for l in pdf[:12]: print("   L", l[:150])
        if len(links) < 15: print("   BODY", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))[:400])
    except Exception as e:
        print("U", u, "ERR", str(e)[:200])
