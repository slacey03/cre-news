"""Probe: north coventry find_docs test."""
import re, sys, requests
sys.path.insert(0, "collectors")
import pagewatch as pw
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
B = "https://northcoventrytownship.com/"
tests = [("government/board_of_supervisors/agendas_minutes.php", "Board of Supervisors", {}),
         ("government/boards_commissions/planning_commission/agendas_minutes.php", "Planning Commission", {"ym": r"PC(?:%20| |-)(20\d\d)-(0[1-9]|1[0-2])"}),
         ("government/boards_commissions/zoning_hearing_board/agendas_minutes.php", "Zoning Hearing Board", {}),
         ("departments/building_codes_zoning/subdivision_and_land_development.php", "Planning Commission", {"undated": True, "keep": True})]
for p, board, opts in tests:
    r = requests.get(B + p, headers=H, timeout=30)
    docs = pw.find_docs(r.text, B + p, board, opts)
    print("PAGE", p, r.status_code, "docs", len(docs))
    for d in sorted(docs, key=lambda d: d["meeting_date"], reverse=True)[:12]:
        print("  D", d["meeting_date"], d["kind"], d["title"][:70], "|", d["url"][-90:])
    if "subdivision" in p:
        for h in sorted(set(re.findall(r'href=["\']([^"\']+)', r.text))):
            if not re.search(r'\.php$|#|revize|^https?://(?!northcov)', h): print("  L", h[:150])
