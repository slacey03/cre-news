"""Probe: why does a complimentary member see 'expired'? Emails are masked."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
conn = connect()
H = '5d06a7b7b0020c7e86741b981839ce6b4d920b7a6674d67c9d79121f5fd87c7a'
mask = lambda e: (e[0] + '***@' + e.split('@')[1]) if e and '@' in e else e
print("member row:", conn.execute("select note, expires_at, expires_at > now() from members where email_hash=%s", (H,)).fetchone())
u = conn.execute("""select email, created_at, last_sign_in_at, email_confirmed_at from auth.users
                    where encode(sha256(convert_to(lower(email),'UTF8')),'hex')=%s""", (H,)).fetchone()
print("sign-in account with that email:", (mask(u[0]), u[1], u[2], u[3]) if u else None)
for e, c, l in conn.execute("""select email, created_at, last_sign_in_at from auth.users
     where email ilike '%skyline%' or email ilike '%sunny%' order by created_at"""):
    h = __import__('hashlib').sha256(e.strip().lower().encode()).hexdigest()
    m = conn.execute("select note, expires_at from members where email_hash=%s", (h,)).fetchone()
    t = conn.execute("select * from trials where email_hash=%s", (h,)).fetchone() if conn.execute("select to_regclass('public.trials')").fetchone()[0] else None
    print("account:", mask(e), "created", c, "last sign-in", l, "| member:", m, "| trial:", t[1:] if t else None)
