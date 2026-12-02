"""Read-only count: how many projects mention drive-throughs, by spelling (dashboard search fields)."""
import os, psycopg
F = "concat_ws(' ', name, address, parcel, applicant, owner, municipality, use, request, zoning, array_to_string(plan_numbers,' '))"
Q = {
  "exact 'drive-thru' (what search matches today)": r"drive-thru",
  "any spelling of drive-through": r"drive[\s\-]*(thru|through)",
  "fast food / quick-service": r"fast[\s\-]*food|quick[\s\-]*serv|\mqsr\M",
  "QSR brands (Wawa, Sheetz, McDonald's, Chick-fil-A, Starbucks, Dunkin, Taco Bell, Wendy's, ...)": r"wawa|sheetz|mcdonald|chick[\s\-]*fil|starbucks|dunkin|taco bell|wendy|burger king|popeyes|chipotle|panera|dutch bros|7[\s\-]*brew|raising cane|checkers|arby|kfc|five guys|jersey mike|primo",
}
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    print("TOTAL", c.execute("select count(*) from pipeline").fetchone()[0])
    for k, rx in Q.items():
        n = c.execute(f"select count(*) from pipeline where {F} ~* %s" if k.startswith("exact") is False else f"select count(*) from pipeline where position(%s in lower({F}))>0", (rx,)).fetchone()[0]
        print("COUNT", n, "|", k)
    for r in c.execute(f"select municipality, name from pipeline where {F} ~* %s order by last_seen desc limit 12", (Q["any spelling of drive-through"],)):
        print("   ", r[0], "|", (r[1] or "")[:80])
