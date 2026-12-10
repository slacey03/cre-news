"""
AI key check: runs before the AI reading steps. One free call to Anthropic (lists models; uses no credits).

- Key accepted         -> exit 0, the AI step runs.
- Key rejected (401/403) -> email the owner (at most once a day), exit 1 so the run shows as FAILED in GitHub.
- Anthropic unreachable / 5xx -> just a warning, exit 0 (a passing outage shouldn't page anyone).

The email goes only to the member marked '(owner)'; the address is looked up from the login record, never stored here.
"""
import json, os, sys, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from db import connect, run_ddl


def key_status():
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return 401, "ANTHROPIC_API_KEY is empty in GitHub secrets"
    req = urllib.request.Request("https://api.anthropic.com/v1/models?limit=1",
                                 headers={"x-api-key": key, "anthropic-version": "2023-06-01"})
    try:
        urllib.request.urlopen(req, timeout=30).read()
        return 200, "ok"
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode()).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        return e.code, msg or e.reason
    except Exception as e:
        return 0, str(e)[:160]


def alert_owner(code, msg):
    import notify
    conn = connect()
    run_ddl(conn, "create table if not exists ops_alerts (kind text primary key, sent_at timestamptz); "
                  "alter table ops_alerts enable row level security;")
    recent = conn.execute("select 1 from ops_alerts where kind = 'ai_key' and sent_at > now() - interval '23 hours'").fetchone()
    if recent:
        print("owner already emailed in the last day; not emailing again"); return
    notify.OWNER.update(h for (h,) in conn.execute("select email_hash from members where note ilike '%%(owner)%%'"))
    rows = conn.execute("""select u.email from auth.users u join members m
                             on m.email_hash = encode(sha256(convert_to(lower(u.email), 'UTF8')), 'hex')
                          where m.note ilike '%%(owner)%%' and u.email is not null""").fetchall()
    run = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
    body = notify.wrap(
        "ZoningTrack's AI key isn't working",
        f"Anthropic rejected the API key (error {code}: {notify.e(msg)}). Until it's replaced, new meeting documents and "
        "news stories are collected but not read. Nothing is lost; they'll be read once the key works.",
        f"""<p style="font:15px/1.5 -apple-system,Segoe UI,Arial,sans-serif;color:#1d2a3a">To fix it:</p>
        <ol style="font:15px/1.6 -apple-system,Segoe UI,Arial,sans-serif;color:#1d2a3a">
          <li>console.anthropic.com &rarr; API Keys &rarr; create a new key (and check whether the old one shows as disabled).</li>
          <li>GitHub &rarr; cre-news &rarr; Settings &rarr; Secrets and variables &rarr; Actions &rarr; edit <b>ANTHROPIC_API_KEY</b> and paste it.</li>
          <li>Tell Claude it's done, and it will catch up on the backlog.</li>
        </ol>
        <p style="font:13px/1.5 -apple-system,Segoe UI,Arial,sans-serif;color:#5b6675">Failed run: <a href="{run}">{run}</a><br>
        You'll get this at most once a day while the key stays broken.</p>""",
        "")
    sent = False
    for (addr,) in rows:
        sent = notify.send(addr, "ZoningTrack: AI key rejected, reading is paused", body) or sent
    if sent:
        conn.execute("""insert into ops_alerts (kind, sent_at) values ('ai_key', now())
                        on conflict (kind) do update set sent_at = now()""")
        conn.commit()
    print("owner emailed" if sent else "could not email the owner (check RESEND_API_KEY)")


def main():
    code, msg = key_status()
    if code == 200:
        print("Anthropic API key OK"); return 0
    if code in (401, 403):
        print(f"::error::Anthropic API key rejected ({code}): {msg}")
        try:
            alert_owner(code, msg)
        except Exception as ex:
            print("alert failed:", str(ex)[:200])
        return 1
    print(f"::warning::Couldn't check the Anthropic key right now ({code}: {msg}); carrying on")
    return 0


if __name__ == "__main__":
    sys.exit(main())
