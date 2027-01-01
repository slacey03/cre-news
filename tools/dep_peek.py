"""Probe: report-page rule dry run + Cumru test."""
import os, re, subprocess, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
SENT = r"[a-z]{3,}[.] +[A-Z][a-z]"
TB = re.compile(r"\bscale\b|\bnorth\b|sheet\s*(no\.?\s*)?\d|\blegend\b|drawn by|checked by|\bdwg\b", re.I)
TECH = re.compile(r"notes?\b|sequence|specification|\bpart \d|engineer|surveyor|tax parcel|deed|\bbmp|erosion|stormwater|planting|seeding|\binv\.|elev", re.I)
hits = []
for d, p, t in c.execute("select document_id, page, text from plan_sheets").fetchall():
    t = t or ""; s = len(re.findall(SENT, t)); w = len(t.split())
    if (s >= 4 and w >= 200 and not TB.search(t) and not TECH.search(t)) or re.search(r"project tracking updated", t, re.I):
        hits.append((d, p, s, w, " ".join(t[:110].split())))
print("RULE HITS", len(hits), "docs", len({h[0] for h in hits}))
for h in hits: print("  ", h)
print(subprocess.run(["python", "-u", "collectors/pagewatch.py", "cumru-berks"], capture_output=True, text=True, timeout=1500).stdout[-3000:])
