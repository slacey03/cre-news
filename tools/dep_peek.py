"""Read-only: project mix by category, and what the dashboard's QSR / drive-thru searches return."""
import os, re, psycopg
BR = ["wawa","sheetz","mcdonald","chick-fil-a","chick fil a","chickfila","starbucks","dunkin","taco bell","wendy's","wendys","burger king","popeyes",
      "chipotle","panera","dutch bros","7 brew","7brew","seven brew","raising cane","checkers","arby","kfc","five guys","jersey mike","primo",
      "wingstop","sonic drive","zaxby","culver's","white castle","qdoba","crumbl","scooter's coffee","tim hortons"]
QSR = re.compile(r"fast[\s-]*food|quick[\s-]*serv|\bqsr\b|drive[\s-]*(thru|through)")
DRV = re.compile(r"drive[\s-]*(thru|through)|drive[\s-]*up window|pick[\s-]*up window")
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    rows = c.execute("select category, lower(concat_ws(' ', name, address, parcel, applicant, owner, municipality, use, request, zoning, category, array_to_string(plan_numbers,' '))), name, municipality from pipeline").fetchall()
    print("TOTAL", len(rows))
    from collections import Counter
    for k, n in Counter(r[0] or "none" for r in rows).most_common(): print("CAT", n, k)
    q = [r for r in rows if QSR.search(r[1]) or any(b in r[1] for b in BR)]
    d = [r for r in rows if DRV.search(r[1])]
    print("QSR_SEARCH", len(q)); print("DRIVE_SEARCH", len(d))
    for r in sorted(q, key=lambda r: r[3] or "")[:60]: print("   ", r[3], "|", (r[2] or "")[:70])
