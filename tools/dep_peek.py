"""Read-only: find the agenda portal behind Muhlenberg's page 446."""
import requests, re
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
r = requests.get("https://www.muhlenbergtwp.com/446/Agendas-Minutes-Portal", headers={"User-Agent": UA}, timeout=40)
h = r.text
for m in re.finditer(r"(?i)(agenda|minutes|portal|meeting)", h):
    seg = h[max(0, m.start() - 160): m.end() + 200]
    if re.search(r"https?://|src=|href=", seg) and not re.search(r"isie|Pages\.|megaMenu", seg):
        print("SEG", re.sub(r"\s+", " ", seg)[:360])
for u in sorted(set(re.findall(r'https?://[^\s"\'<>]+', h))):
    if not re.search(r"muhlenbergtwp\.com/(Common|Areas|Assets|antiforgery|ImageRepository)|facebook|twitter|instagram|youtube|google|civicplus\.com|jquery|cloudflare|fonts|w3\.org|schema\.org", u):
        print("URL", u[:160])
