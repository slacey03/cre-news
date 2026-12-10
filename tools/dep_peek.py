import sys, re
sys.path.insert(0, "tools")
from db import connect
c = connect()
def mask(e):
    u, _, d = (e or "").partition("@"); return (u[:1] + "***@" + d) if d else "?"
rows = c.execute("""
 select encode(sha256(convert_to(lower(u.email),'UTF8')),'hex') h, u.email, u.created_at::date, u.last_sign_in_at::date,
        m.note, m.expires_at::date, (t.started_at + interval '3 days')::date, coalesce(m.plan, '')
   from auth.users u
   left join members m on m.email_hash = encode(sha256(convert_to(lower(u.email),'UTF8')),'hex')
   left join trials t on t.email_hash = encode(sha256(convert_to(lower(u.email),'UTF8')),'hex')
  order by u.created_at""").fetchall()
for h, e, cr, last, note, exp, tend, plan in rows:
    print("U", h[:10], mask(e), "signed_up", cr, "last_login", last, "| member:", (note or "-")[:40], "exp", exp, "| trial_ends", tend, plan)
print("N", len(rows))
print("MEMBERS_NO_LOGIN", c.execute("""select left(email_hash,10), left(note,40), expires_at::date from members m where not exists
  (select 1 from auth.users u where encode(sha256(convert_to(lower(u.email),'UTF8')),'hex') = m.email_hash)""").fetchall())
print("TRIALS", c.execute("select count(*), count(*) filter (where started_at > now() - interval '3 days') from trials").fetchone())
