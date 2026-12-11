import sys, re, collections, requests
sys.path.insert(0, "collectors")
import civicplus as cp
from urllib.parse import urljoin
for base in ["https://www.girardtownship.com", "https://www.upperuwchlan-pa.gov"]:
    s = cp.PoliteSession(base)
    r = s.get(base + "/AgendaCenter"); print("AC", base, r.status_code, r.url, len(r.text))
    docs = cp.parse_agenda_center(r.text, base)
    print("  docs", len(docs), collections.Counter(d["board"] for d in docs).most_common(12))
    print("  kept", len([d for d in docs if cp.KEEP_BOARD.search(d["board"]) and not cp.SKIP_BOARD.search(d["board"])]),
          "latest", max([d["meeting_date"] for d in docs] or [None]))
    if "uwchlan" in base:
        for u in ["/Archive.aspx?AMID=56", "/Archive.aspx"]:
            r = s.get(base + u); print("ARCH", u, r.status_code, len(r.text))
            for m in re.findall(r'<a[^>]+href="([^"]*Archive\.aspx\?(?:ADID|AMID)=\d+)"[^>]*>(.*?)</a>', r.text, re.I | re.S)[:60]:
                print("   ", m[0], re.sub(r"<[^>]+>|\s+", " ", m[1]).strip()[:90])
UA = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com/about.html)"}
import time
for u in ["https://northheidelbergtwp.org/board-of-supervisors-meetings/", "https://northheidelbergtwp.org/planning-commission/"]:
    time.sleep(31)
    r = requests.get(u, headers=UA, timeout=30); print("NH", u, r.status_code, len(r.text))
    for h, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S):
        if re.search(r"\.pdf|agenda|minute|uploads", h, re.I): print("   ", h, "|", re.sub(r"<[^>]+>|\s+", " ", t).strip()[:60])
