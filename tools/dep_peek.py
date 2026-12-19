"""Probe (read-only): document pages on functional-gov-wp sites."""
import re, requests
UA = "ZoningTrack (zoningtrack.com)"
for u in ["https://www.fountainhill.org/document/council-meeting-minutes-october-5th-2026/",
          "https://www.fountainhill.org/document/planning-commision-agenda-september-14th-2026/",
          "https://penargylborough.com/document/council-agenda-december-14th-2026/"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    print("PAGE", u, r.status_code, len(r.text))
    for m in re.finditer(r'<(a|iframe|embed|object|source)\b[^>]*(href|src|data)=["\']([^"\']+)["\'][^>]*>', r.text, re.I):
        v = m.group(3)
        if re.search(r'(\.pdf|download|uploads/20|docs\.google|viewer|attachment|file)', v, re.I) and 'elementor' not in v:
            print("  E", m.group(0)[:300])
    i = r.text.find('entry-content'); print("  BODY", re.sub(r'\s+', ' ', r.text[i:i+1500])[:1500] if i > 0 else '-')
