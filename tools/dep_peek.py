"""Probe: north coventry new site."""
import re, requests
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
B = "https://northcoventrytownship.com/"
for p in ["government/board_of_supervisors/agendas_minutes.php", "government/boards_commissions/planning_commission/index.php",
          "government/boards_commissions/planning_commission/agendas_minutes.php", "government/boards_commissions/zoning_hearing_board/index.php",
          "government/boards_commissions/index.php"]:
    try:
        r = requests.get(B + p, headers=H, timeout=30)
        print("GET", p, r.status_code, len(r.text))
        links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.S)
        n = 0
        for h, t in links:
            t = re.sub(r'<[^>]+>|\s+', ' ', t).strip()
            if re.search(r'\.pdf|download|document|file|agenda|minut|planning|zoning|board', h + t, re.I):
                n += 1
                if n <= 40: print("  L", h, "|", t[:60])
        print("  total", n)
    except Exception as e: print("ERR", p, e)
