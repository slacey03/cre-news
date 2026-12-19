"""Probe (read-only): document pages on functional-gov-wp sites."""
import re, requests
UA = "ZoningTrack (zoningtrack.com)"
for u in ["https://www.fountainhill.org/document/planning-commision-agenda-september-14th-2026/",
          "https://penargylborough.com/document/council-agenda-december-14th-2026/"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    t = r.text
    print("PAGE", u, r.status_code, len(t))
    for kw in ['.pdf', 'download', 'fgov', 'document-', 'wp-content/uploads/20']:
        for m in list(re.finditer(re.escape(kw), t, re.I))[:6]:
            print("  K", kw, "|", re.sub(r'\s+', ' ', t[max(0, m.start()-250):m.start()+200]))
    j = t.find('<main'); print("  MAIN", re.sub(r'\s+', ' ', re.sub(r'<(script|style)[^>]*>.*?</\1>', '', t[j:j+20000], flags=re.S))[:2500])
for u in ["https://www.cityofarnoldpa.org/agenda-and-meeting-minutes/agenda", "https://www.cityofarnoldpa.org/agenda-and-meeting-minutes/meeting-minutes",
          "https://www.dicksoncityborough.org/en-US"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    print("PAGE", u, r.status_code, len(r.text))
    for l in dict.fromkeys(re.findall(r'href=["\']([^"\']+)', r.text)):
        if not re.search(r'\.(css|js|png|jpg|ico|svg)(\?|$)', l): print("  L", l[:170])
