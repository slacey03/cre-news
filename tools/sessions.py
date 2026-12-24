"""One login per person: a 2-device limit and a weekly private sharing report for the owner.

  enforce - every 15 minutes: an account signed in on more than 2 devices keeps its 2 most recently used sign-ins;
            older ones are signed out (their refresh tokens go with them, so that device is logged out within the
            hour). The owner's account is exempt. Each run also notes which networks and devices each account used
            today, so the weekly report can see sharing even after sign-ins are removed.
  report  - Mondays: a short email to the owner's address only, listing accounts that look shared (sign-ins from 3+
            different networks on one day, or 3+ devices pushed out by the limit in a week). Nothing is sent to members.

Private: session_seen and session_limit have row level security on and no policies; networks are kept as /24 (IPv4)
or /48 (IPv6) prefixes, not full addresses, and are deleted after 30 days. Logs print counts only.

  python tools/sessions.py enforce
  python tools/sessions.py report
"""
import json, os, sys, urllib.request
from datetime import date
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

LIMIT = 2
OWNER_TO_HASH = "05eb1d5eeff45c863f1b9a25799520d8c0a3c630167b4c47bc710e9c0e496b52"   # owner's report address (sha256)
DDL = """
create table if not exists session_seen (user_id uuid not null, day date not null, net text not null, device text not null,
  primary key (user_id, day, net, device));
create table if not exists session_limit (id bigserial primary key, user_id uuid not null, at timestamptz default now(), removed int);
alter table session_seen enable row level security;
alter table session_limit enable row level security;
revoke all on session_seen, session_limit from anon, authenticated;
"""
OWNERS = """select u.id from auth.users u join members m
              on m.email_hash = encode(sha256(convert_to(lower(u.email), 'UTF8')), 'hex')
             where m.note ilike '%(owner)%'"""
LAST_USED = "coalesce(s.refreshed_at::timestamptz, s.updated_at, s.created_at)"
DEVICE = """case when s.user_agent ~* 'iphone|ipad' then 'iPhone/iPad' when s.user_agent ~* 'android' then 'Android'
                 when s.user_agent ~* 'macintosh|mac os' then 'Mac' when s.user_agent ~* 'windows' then 'Windows'
                 when s.user_agent ~* 'linux|cros' then 'Linux/Chromebook' else 'Other' end
            || ' ' || case when s.user_agent ~* 'edg/' then 'Edge' when s.user_agent ~* 'chrome|crios' then 'Chrome'
                 when s.user_agent ~* 'firefox|fxios' then 'Firefox' when s.user_agent ~* 'safari' then 'Safari' else '' end"""


def enforce(conn):
    conn.execute(DDL); conn.commit()
    with conn.transaction():
        conn.execute(f"""insert into session_seen (user_id, day, net, device)
            select distinct s.user_id, current_date,
                   host(network(set_masklen(s.ip, case when family(s.ip) = 4 then 24 else 48 end))), {DEVICE}
            from auth.sessions s where s.ip is not null and {LAST_USED} >= current_date
            on conflict do nothing""")
        extra = conn.execute(f"""
            select s.id, s.user_id from (
              select s.id, s.user_id, row_number() over (partition by s.user_id order by {LAST_USED} desc) rn
              from auth.sessions s where s.user_id not in ({OWNERS})) s
            where s.rn > {int(LIMIT)}""").fetchall()
        if extra:
            conn.execute("delete from auth.sessions where id = any(%s)", ([i for i, _ in extra],))
            per = {}
            for _, u in extra:
                per[u] = per.get(u, 0) + 1
            conn.cursor().executemany("insert into session_limit (user_id, removed) values (%s, %s)", list(per.items()))
        conn.execute("delete from session_seen where day < current_date - 30")
        conn.execute("delete from session_limit where at < now() - interval '90 days'")
    conn.commit()
    print(f"sessions: {len(extra)} older sign-ins signed out across {len({u for _, u in extra})} accounts")


def report(conn):
    conn.execute(DDL); conn.commit()
    key = os.environ.get("RESEND_API_KEY", "").strip()
    to = conn.execute("select email from auth.users where encode(sha256(lower(email)::bytea), 'hex') = %s limit 1",
                      (OWNER_TO_HASH,)).fetchone()
    if not to or not key:
        sys.exit("sessions report: owner address or RESEND_API_KEY not found; nothing sent")
    rows = conn.execute(f"""
        with nets as (select user_id, max(n) busiest, count(distinct day) days from
                        (select user_id, day, count(distinct net) n from session_seen where day >= current_date - 7 group by 1, 2) d
                      group by 1),
             devs as (select user_id, count(distinct device) devices, string_agg(distinct device, ', ') kinds
                      from session_seen where day >= current_date - 7 group by 1),
             cut as (select user_id, sum(removed) removed from session_limit where at >= now() - interval '7 days' group by 1)
        select u.email, coalesce(n.busiest, 0), coalesce(d.devices, 0), coalesce(d.kinds, ''), coalesce(c.removed, 0)
        from auth.users u left join nets n on n.user_id = u.id left join devs d on d.user_id = u.id left join cut c on c.user_id = u.id
        where u.id not in ({OWNERS}) and (coalesce(n.busiest, 0) >= 3 or coalesce(c.removed, 0) >= 3)
        order by coalesce(c.removed, 0) desc, coalesce(n.busiest, 0) desc""").fetchall()
    active = conn.execute("select count(distinct user_id) from session_seen where day >= current_date - 7").fetchone()[0]
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;")
    if rows:
        body = ("<p>Accounts that may be shared this past week (others' sign-ins or several locations on one day):</p>"
                "<table cellpadding='6' style='border-collapse:collapse;font:14px Arial'><tr style='background:#F3F5F8'>"
                "<th align='left'>Account</th><th>Most networks in one day</th><th>Devices seen</th><th>Signed out by the 2-device limit</th></tr>"
                + "".join(f"<tr><td>{esc(e)}</td><td align='center'>{b}</td><td>{d} ({esc(k)})</td><td align='center'>{r}</td></tr>"
                          for e, b, d, k, r in rows)
                + "</table><p>A friendly note usually does it: ZoningTrack is one login per person. Nothing has been sent to them.</p>")
    else:
        body = "<p>No signs of shared logins this past week.</p>"
    body += f"<p style='color:#646B74'>{active} accounts signed in during the week.</p>"
    payload = {"from": "ZoningTrack <alerts@zoningtrack.com>", "to": [to[0]],
               "subject": f"Login sharing check, week of {date.today():%b %-d}", "html": body}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(payload).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "zoningtrack-sessions"})
    urllib.request.urlopen(req, timeout=60).read()
    print(f"sessions report: {len(rows)} flagged accounts, {active} active; sent to the owner")


if __name__ == "__main__":
    mode = (sys.argv[1:] or ["enforce"])[0]
    c = connect()
    enforce(c) if mode == "enforce" else report(c) if mode == "report" else sys.exit("mode: enforce | report")
