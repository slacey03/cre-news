"""Email new member feedback (feedback.html) to hello@zoningtrack.com. Runs every 15 minutes with the sessions job.

Each message goes as its own email, with Reply-To set to the member so Seth can answer by hitting Reply.
Nothing about the member is printed to the (public) run log: only counts.
"""
import html, json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

TO = "hello@zoningtrack.com"
GREEN, INK, SOFT, RULE = "#237449", "#1b2330", "#5b6573", "#e3e7ec"
e = lambda s: html.escape(str(s or ""))


def body(email, plan, page, message, when):
    msg = e(message).replace("\n", "<br>")
    return f"""<!DOCTYPE html><html><body style="margin:0;background:#f4f6f8">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f8"><tr><td align="center" style="padding:24px 12px">
<table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;background:#fff;border:1px solid {RULE}">
<tr><td style="background:{GREEN};padding:18px 24px;font:700 18px Georgia,serif;color:#fff">ZoningTrack</td></tr>
<tr><td style="padding:24px">
  <div style="font:600 11px/1.4 Arial,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:{SOFT}">Member feedback</div>
  <div style="font:15px/1.6 Arial,sans-serif;color:{INK};margin:12px 0 18px;padding:14px 16px;background:#f4f6f8;border-left:3px solid {GREEN}">{msg}</div>
  <table cellpadding="0" cellspacing="0" style="font:13px/1.7 Arial,sans-serif;color:{SOFT}">
    <tr><td style="padding-right:14px">From</td><td style="color:{INK}">{e(email)}</td></tr>
    <tr><td style="padding-right:14px">Plan</td><td style="color:{INK}">{e(plan)}</td></tr>
    <tr><td style="padding-right:14px">Page</td><td style="color:{INK}">{e(page or 'Not given')}</td></tr>
    <tr><td style="padding-right:14px">Sent</td><td style="color:{INK}">{e(when)}</td></tr>
  </table>
</td></tr>
<tr><td style="padding:16px 24px;border-top:1px solid {RULE};font:12px/1.6 Arial,sans-serif;color:{SOFT}">Hit Reply to answer this member directly.</td></tr>
</table></td></tr></table></body></html>"""


def main():
    key = os.environ.get("RESEND_API_KEY", "").strip()
    if not key:
        sys.exit("feedback: RESEND_API_KEY not set; nothing sent")
    conn = connect()
    rows = conn.execute("""
        select f.id, u.email,
               coalesce(case m.plan when 'bundle' then 'ZoningTrack + NewsTracker' when 'zoning' then 'ZoningTrack' when 'news' then 'NewsTracker' end
                        || case when m.note = 'trial' then ' (free trial)' else '' end, 'No active plan'),
               f.page, f.message, to_char(f.created_at at time zone 'America/New_York', 'Mon DD, YYYY HH12:MI AM')
        from feedback f join auth.users u on u.id = f.user_id
        left join members m on m.email_hash = encode(sha256(convert_to(lower(u.email), 'UTF8')), 'hex')
        where f.sent_at is null order by f.created_at limit 50""").fetchall()
    sent = 0
    for fid, email, plan, page, message, when in rows:
        first = " ".join(message.split())[:60]
        payload = {"from": "ZoningTrack <alerts@zoningtrack.com>", "to": [TO], "reply_to": email,
                   "subject": f"Feedback: {first}{'…' if len(message) > 60 else ''}", "html": body(email, plan, page, message, when)}
        req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(payload).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                              "User-Agent": "zoningtrack-feedback"})
        try:
            urllib.request.urlopen(req, timeout=60).read()
        except Exception as x:
            print(f"feedback: one message not sent yet ({type(x).__name__}); will retry next run")
            continue
        conn.execute("update feedback set sent_at = now() where id = %s", (fid,)); conn.commit()
        sent += 1
    print(f"feedback: {sent} sent, {len(rows) - sent} waiting")


if __name__ == "__main__":
    main()
