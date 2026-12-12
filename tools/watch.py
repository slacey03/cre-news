"""Watchlist: what changed on starred projects, and new projects inside watched areas. One email per member.

  python tools/watch.py            # record today's changes, then send (owner-only until EMAILS_LIVE=yes, same as notify.py)
  python tools/watch.py preview    # record changes; write out/watch_preview.html for the owner's own watchlist; send nothing

Changes are found by comparing each starred project with what it looked like last night (watch_state):
  date      a new or moved upcoming meeting/hearing date (from the project's timeline)
  decision  approved, denied or withdrawn
  plans     new plan sheets linked to the project
  meeting   discussed at another meeting (no new date or decision)
  news      a new linked news article
The first night a project is starred only records its state, so starring never sends old news.
Watched areas send projects first found after the area was saved, inside its shape, with town activity in the last 45 days.
Members choose daily / weekly (Mondays) / off and which kinds of change (email_prefs.watch_freq, watch_kinds).
"""
import hashlib, json, math, os, sys
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
import notify as N

TODAY = date.today()
RECENT_DAYS = 45
CLOSED = ("approved", "denied", "withdrawn")
CARD_COLS = "id, municipality, county, name, address, category, square_feet, acres, size, status, request, use, lat, lon, last_seen"


def fmt(d):
    try:
        return datetime.strptime(str(d)[:10], "%Y-%m-%d").strftime("%b %-d")
    except ValueError:
        return str(d)


def next_meeting(timeline):
    today = TODAY.isoformat()
    future = [t for t in (timeline or []) if t.get("date") and str(t["date"]) >= today and t.get("kind") != "news"]
    return min(future, key=lambda t: str(t["date"])) if future else None


def last_entry(timeline):
    past = [t for t in (timeline or []) if t.get("date") and str(t["date"]) <= TODAY.isoformat()]
    return max(past, key=lambda t: str(t["date"])) if past else None


def record_changes(conn):
    ids = [r[0] for r in conn.execute("select distinct pipeline_id from watch_stars")]
    if not ids:
        return 0
    rows = conn.execute("select id, stage, status, outcome, mentions, timeline, news from pipeline where id = any(%s)", (ids,)).fetchall()
    sheets = dict(conn.execute("select project_id, count(*) from plan_links where project_id = any(%s) group by 1", (ids,)).fetchall())
    state = {r[0]: r[1:] for r in conn.execute(
        "select pipeline_id, stage, status, mentions, next_date, plan_sheets, news from watch_state where pipeline_id = any(%s)", (ids,))}
    events, states = [], []
    for pid, stage, status, outcome, mentions, tl, news in rows:
        news = news if isinstance(news, list) else []
        nm = next_meeting(tl)
        nd = str(nm["date"])[:10] if nm else None
        ps = int(sheets.get(pid, 0))
        old = state.get(pid)
        if old:
            _ostage, ostatus, omentions, onext, oplans, onews = old
            mine = []
            if nd and str(onext or "") != nd:
                mine.append((pid, "date", f"{nm.get('board') or 'Meeting'}{' · ' + nm['kind'] if nm.get('kind') else ''} on {fmt(nd)}", nd))
            if status != ostatus and status in CLOSED:
                le = last_entry(tl) or {}
                mine.append((pid, "decision", f"{status.title()}{' by the ' + le['board'] if le.get('board') else ''}"
                             + (f": {outcome[:160]}" if outcome else ""), le.get("date")))
            if ps > (oplans or 0):
                n = ps - (oplans or 0)
                mine.append((pid, "plans", f"New plans posted ({n} sheet{'s' if n != 1 else ''})", None))
            if (mentions or 0) > (omentions or 0) and not any(k in ("date", "decision") for _, k, _, _ in mine):
                le = last_entry(tl) or {}
                mine.append((pid, "meeting", f"Discussed at the {le.get('board') or 'board'}"
                             + (f": {le['request'][:160]}" if le.get("request") else ""), le.get("date")))
            if len(news) > (onews or 0):
                n = news[-1] if news else {}
                mine.append((pid, "news", f"In the news: {n.get('headline') or 'new article'}" + (f" ({n['outlet']})" if n.get("outlet") else ""), n.get("date")))
            events += mine
        states.append((pid, stage, status, mentions, nd, ps, len(news)))
    with conn.cursor() as c:
        c.executemany("insert into watch_events (pipeline_id, kind, detail, on_date) values (%s, %s, %s, %s)", events)
        c.executemany("""insert into watch_state (pipeline_id, stage, status, mentions, next_date, plan_sheets, news, updated_at)
                         values (%s, %s, %s, %s, %s, %s, %s, now())
                         on conflict (pipeline_id) do update set stage = excluded.stage, status = excluded.status, mentions = excluded.mentions,
                           next_date = excluded.next_date, plan_sheets = excluded.plan_sheets, news = excluded.news, updated_at = now()""", states)
    conn.commit()
    print(f"watch: {len(ids)} starred projects, {len(events)} changes recorded")
    return len(events)


# ---------- areas ----------
def miles(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))


def inside(shape, lat, lon):
    if shape.get("type") == "circle":
        return miles(shape["center"], (lat, lon)) <= float(shape["miles"])
    pts, hit = shape.get("points") or [], False
    j = len(pts) - 1
    for i in range(len(pts)):
        (yi, xi), (yj, xj) = pts[i], pts[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
            hit = not hit
        j = i
    return hit


# ---------- email ----------
KIND_OF_PREF = {"date": "date", "meeting": "date", "decision": "decision", "plans": "plans", "news": "news"}
BADGE = {"date": "Next date", "meeting": "Update", "decision": "Decision", "plans": "New plans", "news": "In the news"}


def build(conn, uid, rows_by_id, kinds):
    """Return (subject, body, star event ids, {area id: [project ids]}, intro) for one member, or None if nothing new."""
    stars = conn.execute("select pipeline_id, coalesce(name, ''), created_at from watch_stars where user_id = %s", (uid,)).fetchall()
    sent = {(r, i) for r, i in conn.execute("select ref, item from watch_sent where user_id = %s", (uid,))}
    events = []
    if stars:
        made = {p: c for p, _, c in stars}
        for eid, pid, kind, detail, on, at in conn.execute(
                "select id, pipeline_id, kind, detail, on_date, created_at from watch_events where pipeline_id = any(%s) order by created_at",
                ([p for p, _, _ in stars],)):
            if at >= made[pid] and ("star", str(eid)) not in sent and KIND_OF_PREF.get(kind, kind) in kinds:
                events.append((eid, pid, kind, detail, on))
    areas = conn.execute("select id, name, shape, created_at from watch_areas where user_id = %s and alert", (uid,)).fetchall()
    hits = {}
    if areas:
        found = dict(conn.execute("select id, found_at from project_found").fetchall())
        recent = TODAY - timedelta(days=RECENT_DAYS)
        for aid, name, shape, created in areas:
            shape = shape if isinstance(shape, dict) else json.loads(shape)
            new = [r for r in rows_by_id.values() if r["lat"] is not None and r["last_seen"] and r["last_seen"] >= recent
                   and found.get(r["id"]) and found[r["id"]] >= created and (f"area:{aid}", r["id"]) not in sent
                   and inside(shape, float(r["lat"]), float(r["lon"]))]
            if new:
                hits[aid] = (name, sorted(new, key=lambda r: r["last_seen"], reverse=True))
    if not events and not hits:
        return None
    body = ""
    sec = lambda t: f'<tr><td style="padding:22px 0 4px;font:700 12px Arial,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:{N.NAVY}">{N.e(t)}</td></tr>'
    for aid, (name, new) in hits.items():
        body += sec(f"New in {name}") + "".join(N.card(r, "New") for r in new[:25])
        if len(new) > 25:
            body += f'<tr><td style="padding:8px 0;font:13px Arial,sans-serif"><a href="{N.SITE}/property-watch?area={aid}" style="color:{N.NAVY}">See all {len(new)} on the map →</a></td></tr>'
    if events:
        body += sec("Updates on your starred projects")
        names = {p: n for p, n, _ in stars}
        for eid, pid, kind, detail, on in events[:40]:
            r = rows_by_id.get(pid)
            title = (r or {}).get("name") or names.get(pid) or "A starred project"
            where = (r or {}).get("municipality") or ""
            link = N.project_url(r) if r else f"{N.SITE}/watchlist"
            body += f"""<tr><td style="padding:12px 0;border-top:1px solid {N.RULE}">
              <div style="font:600 11px/1.4 Arial,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:{N.SOFT}">{N.e(where)} · <span style="color:#b5651d">{N.e(BADGE.get(kind, 'Update'))}</span></div>
              <a href="{N.e(link)}" style="font:600 16px/1.35 Georgia,serif;color:{N.NAVY};text-decoration:none">{N.e(title)}</a>
              <div style="font:14px/1.5 Arial,sans-serif;color:{N.INK};margin-top:3px">{N.e(detail)}</div></td></tr>"""
    body += f'<tr><td style="padding:18px 0 0;font:14px Arial,sans-serif"><a href="{N.SITE}/watchlist" style="color:{N.NAVY};font-weight:600">Open My Watchlist →</a></td></tr>'
    n_new = sum(len(v[1]) for v in hits.values())
    if hits:
        first = next(iter(hits.values()))[0]
        subj = f"{n_new} new project{'s' if n_new != 1 else ''} in {first}" + (f" and {len(hits) - 1} more area{'s' if len(hits) > 2 else ''}" if len(hits) > 1 else "")
        if events:
            subj += f", plus {len(events)} update{'s' if len(events) != 1 else ''}"
    else:
        subj = f"{len(events)} update{'s' if len(events) != 1 else ''} on your starred projects"
    intro = " · ".join(x for x in [f"{n_new} new project{'s' if n_new != 1 else ''} in your watched areas" if hits else "",
                                  f"{len(events)} update{'s' if len(events) != 1 else ''} on starred projects" if events else ""] if x)
    return subj, body, [str(e[0]) for e in events], {aid: [r["id"] for r in v[1]] for aid, v in hits.items()}, intro


def run(conn, preview=False):
    record_changes(conn)
    users = {r[0] for r in conn.execute("select user_id from watch_stars union select user_id from watch_areas where alert")}
    if not users:
        print("watch: nobody is watching anything yet"); return
    rows = conn.execute(f"select {CARD_COLS} from pipeline").fetchall()
    names = CARD_COLS.replace(" ", "").split(",")
    rows_by_id = {r[0]: dict(zip(names, r)) for r in rows}
    prefs = {u: (f, k) for u, f, k in conn.execute("select user_id, watch_freq, watch_kinds from email_prefs")}
    people = {uid: (email, on, tok) for uid, email, on, tok in N.recipients(conn, "alerts")}
    stats = dict(members=len(users), emails=0, held=0, quiet=0)
    for uid in users:
        if uid not in people or not people[uid][1]:
            continue
        email, _, tok = people[uid]
        if preview and hashlib.sha256(email.strip().lower().encode()).hexdigest() not in N.OWNER:
            continue
        freq, kinds = prefs.get(uid, ("daily", ["date", "decision", "plans"]))
        if not preview and (freq == "off" or (freq == "weekly" and TODAY.weekday() != 0)):
            continue
        got = build(conn, uid, rows_by_id, set(kinds or []))
        if not got:
            stats["quiet"] += 1; continue
        subj, body, eids, area_ids, intro = got
        tok = N.token_for(conn, uid, tok); conn.commit()
        doc = N.wrap("Your ZoningTrack watchlist", N.e(intro) + ".", body, N.footer(tok, "alerts"))
        if preview:
            os.makedirs("out", exist_ok=True)
            open("out/watch_preview.html", "w").write(doc)
            print(f"preview written: {subj}"); return
        if N.send(email, subj[:140], doc, tok, "alerts"):
            stats["emails"] += 1
        else:
            stats["held"] += 1
        with conn.cursor() as c:   # held emails count as sent too, so going live never sends a backlog
            c.executemany("insert into watch_sent (user_id, ref, item) values (%s, 'star', %s) on conflict do nothing", [(uid, e) for e in eids])
            c.executemany("insert into watch_sent (user_id, ref, item) values (%s, %s, %s) on conflict do nothing",
                          [(uid, f"area:{a}", p) for a, ps in area_ids.items() for p in ps])
        conn.commit()
    if preview:
        print("preview: nothing new on the owner's watchlist yet"); return
    print(f"watch emails: {stats} {'(dry run: no RESEND_API_KEY)' if not N.KEY else ''}")


if __name__ == "__main__":
    conn = connect()
    N.OWNER.update(h for (h,) in conn.execute("select email_hash from members where note ilike '%(owner)%'"))
    run(conn, preview=len(sys.argv) > 1 and sys.argv[1] == "preview")
