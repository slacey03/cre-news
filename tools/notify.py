"""Member emails: saved-search alerts (daily) and the weekly digest (Mondays).

  python tools/notify.py alerts      # every saved search set to daily (and weekly ones on Mondays)
  python tools/notify.py digest      # weekly digest to members who haven't turned it off
  python tools/notify.py preview     # write the digest to out/digest_preview.html, send nothing

Sends through Resend when RESEND_API_KEY is set; without it, it's a dry run that only reports counts.
Emails are read from Supabase sign-ins (auth.users) at send time and are never written to the repo or logs.
Matching follows the dashboard's own filters (dashboard.html matches()/searchHit()) so an alert = what the member would see.
"""
import html, json, os, re, sys, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

SITE = "https://zoningtrack.com"
FROM = os.environ.get("MAIL_FROM", "ZoningTrack <alerts@zoningtrack.com>")
KEY = os.environ.get("RESEND_API_KEY", "").strip()
RECENT_DAYS = 45            # only projects with town activity in the last 45 days count as news (keeps backfills out)
TODAY = date.today()

GROUPS = {"commercial": ["retail", "restaurant", "office", "medical", "hotel/hospitality", "mixed-use", "redevelopment property"],
          "industrial": ["industrial/warehouse"], "residential": ["multifamily", "residential subdivision", "residential minor"],
          "zoning": ["zoning text or map amendment"]}
DEAD = ["denied", "withdrawn", "stalled"]
QSR_BRANDS = ["wawa", "sheetz", "mcdonald", "chick-fil-a", "chick fil a", "chickfila", "starbucks", "dunkin", "taco bell", "wendy's", "wendys",
              "burger king", "popeyes", "chipotle", "panera", "dutch bros", "7 brew", "7brew", "seven brew", "raising cane", "checkers", "arby", "kfc",
              "five guys", "jersey mike", "primo", "wingstop", "sonic drive", "zaxby", "culver's", "white castle", "qdoba", "crumbl", "scooter's coffee", "tim hortons"]
SYNONYMS = [
    (r"^(qsr|quick[\s-]*serv\w*|fast[\s-]*food)$", [r"fast[\s-]*food|quick[\s-]*serv|\bqsr\b|drive[\s-]*(thru|through)"] + QSR_BRANDS),
    (r"^drive[\s-]*(thru|through|in)?$", [r"drive[\s-]*(thru|through)|drive[\s-]*up window|pick[\s-]*up window"]),
    (r"^(c[\s-]*store|convenience( store)?|gas station|fuel)$", [r"convenience|c[\s-]*store|fuel|gas station|gasoline|wawa|sheetz|turkey hill|royal farms|rutter|quick ?chek|7[\s-]*eleven|weis gas|giant gas"]),
    (r"^(mob|medical office( building)?)$", [r"medical office|\bmob\b|urgent care|outpatient|clinic|physician|dental office"]),
    (r"^(self[\s-]*storage|mini[\s-]*storage|storage)$", [r"self[\s-]*storage|mini[\s-]*storage|storage units?|storage facility"]),
    (r"^(warehouse|industrial|logistics|distribution)$", [r"warehouse|logistics|distribution|industrial|flex space|fulfillment"]),
    (r"^(multifamily|multi[\s-]*family|apartments?)$", [r"apartment|multi[\s-]*family|dwelling units|townhouse|townhome"]),
    (r"^(car ?wash)$", [r"car[\s-]*wash|auto wash|express wash"]),
    (r"^(data ?center)$", [r"data[\s-]*cent(er|re)|server farm|hyperscale"]),
]


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"[’‘'`´]", "", (s or "").lower())).strip()


def search_hit(hay, q):
    for rx, terms in SYNONYMS:
        if re.search(rx, q):
            # brand names are plain text (normalized); patterns are regexes
            return any((norm(t) in hay) if t in QSR_BRANDS else re.search(t, hay) for t in terms)
    return q in hay


PLAN_IDS = set()   # projects with plan sheets matched to them (plan_links); filled in load()


def matches(r, f):
    rg = f.get("range", "all")
    if rg not in (None, "", "all") and (not r["last_seen"] or r["last_seen"] < TODAY - timedelta(days=int(rg))): return False
    # newer saved searches hold lists (counties; towns as "Municipality|County"); older ones one county / one town name
    cs = f.get("counties") or ([f["county"]] if f.get("county", "all") not in (None, "", "all") else [])
    if cs and not any(c.strip() in cs for c in (r["county"] or "").split("/")): return False   # Bethlehem: "Northampton/Lehigh"
    if f.get("hide_minor", True) and r["category"] in ("residential minor", "property maintenance"): return False
    ts = f.get("towns")
    if ts:
        if f"{r['municipality']}|{r['county'] or ''}" not in ts: return False
    elif f.get("township", "all") not in (None, "", "all") and r["municipality"] != f["township"]: return False
    if f.get("dep_only") and "PA DEP" not in (r["boards"] or []): return False
    if f.get("plans_only") and str(r["id"]) not in PLAN_IDS: return False
    st = f.get("status", "all")
    if st == "dead":
        if r["status"] not in DEAD: return False
    elif st == "live":
        if r["status"] not in ("active", "approved", "extension requested", "under construction"): return False
    elif st != "all" and r["status"] != st: return False
    g = f.get("group", "all")
    if g != "all" and r["category"] not in GROUPS.get(g, []): return False
    q = norm(f.get("q"))
    if q:
        hay = " ".join(str(x or "") for x in [r["name"], r["address"], r["parcel"], r["applicant"], r["owner"], r["municipality"], r["use"],
                                               r["request"], r["zoning"], r["category"], " ".join(r["plan_numbers"] or []),
                                               " ".join(n.get("headline", "") for n in (r["news"] or []))])
        if not search_hit(norm(hay), q): return False
    return True


COLS = "id, municipality, county, name, address, parcel, plan_numbers, owner, applicant, zoning, use, size, acres, square_feet, category, " \
       "stage, outcome, request, boards, first_seen, last_seen, status, news"


def load(conn):
    cur = conn.execute(f"select {COLS} from pipeline")
    names = [d.name for d in cur.description]
    rows = [dict(zip(names, r)) for r in cur.fetchall()]
    # remember when each project first appeared here (first run: everything counts as already known)
    empty = not conn.execute("select exists (select 1 from project_found)").fetchone()[0]
    with conn.cursor() as c:
        c.executemany("insert into project_found (id, found_at) values (%s, %s) on conflict do nothing",
                      [(r["id"], datetime(2000, 1, 1, tzinfo=timezone.utc) if empty else datetime.now(timezone.utc)) for r in rows])
    conn.commit()
    found = dict(conn.execute("select id, found_at from project_found").fetchall())
    for r in rows:
        r["found_at"] = found.get(r["id"])
    try:
        PLAN_IDS.update(str(x) for (x,) in conn.execute("select distinct project_id from plan_links").fetchall())
    except Exception:
        conn.rollback()
    return rows


def recipients(conn, kind):
    """Active members who signed in at least once, with their email preference. Emails stay in memory only."""
    col = "digest" if kind == "digest" else "alerts"
    rows = conn.execute(f"""
        select u.id, u.email, coalesce(p.{col}, true), p.token
          from auth.users u join members m
            on m.email_hash = encode(sha256(convert_to(lower(u.email), 'UTF8')), 'hex')
          left join email_prefs p on p.user_id = u.id
         where (m.expires_at is null or m.expires_at > now()) and u.email is not null""").fetchall()
    if kind == "digest":   # people whose free trial ended still get the weekly digest (unsubscribe link in every email)
        rows += conn.execute("""
            select u.id, u.email, coalesce(p.digest, true), p.token
              from auth.users u join trials t on t.email_hash = encode(sha256(convert_to(lower(u.email), 'UTF8')), 'hex')
              left join email_prefs p on p.user_id = u.id
             where u.email is not null""").fetchall()
        seen = set(); rows = [r for r in rows if not (r[0] in seen or seen.add(r[0]))]
    return rows


def token_for(conn, uid, token):
    if token: return token
    return conn.execute("insert into email_prefs (user_id) values (%s) on conflict (user_id) do update set updated_at = now() "
                        "returning token", (uid,)).fetchone()[0]


# ---------- email rendering ----------
NAVY, INK, SOFT, RULE = "#237449", "#1b2330", "#5b6573", "#e3e7ec"


def e(s): return html.escape(str(s or ""))


def project_url(r, f=None):
    q = {"p": r["id"]}
    if f: q["f"] = json.dumps(f, separators=(",", ":"))
    return f"{SITE}/dashboard?{urllib.parse.urlencode(q)}"


def size_of(r):
    if r.get("square_feet"): return f"{int(r['square_feet']):,} sq ft"
    if r.get("acres"): return f"{float(r['acres']):g} acres"
    return r.get("size") or ""


def card(r, badge=""):
    where = ", ".join(x for x in [r["municipality"], f"{r['county']} County" if r["county"] else ""] if x)
    meta = " · ".join(x for x in [r["category"], size_of(r), (r["status"] or "").replace("active", "")] if x)
    req = (r["request"] or r["use"] or "")[:220]
    return f"""<tr><td style="padding:14px 0;border-top:1px solid {RULE}">
      <div style="font:600 11px/1.4 Arial,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:{SOFT}">{e(where)}{' · <span style="color:#b5651d">' + e(badge) + '</span>' if badge else ''}</div>
      <a href="{e(project_url(r))}" style="font:600 16px/1.35 Georgia,serif;color:{NAVY};text-decoration:none">{e(r['name'])}</a>
      {f'<div style="font:13px/1.4 Arial,sans-serif;color:{INK}">{e(r["address"])}</div>' if r.get("address") else ''}
      <div style="font:13px/1.5 Arial,sans-serif;color:{SOFT};margin-top:3px">{e(meta)}</div>
      {f'<div style="font:13px/1.5 Arial,sans-serif;color:{INK};margin-top:4px">{e(req)}</div>' if req else ''}
    </td></tr>"""


def wrap(title, intro, body, footer):
    return f"""<!DOCTYPE html><html><body style="margin:0;background:#f4f6f8">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f8"><tr><td align="center" style="padding:24px 12px">
<table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;background:#fff;border:1px solid {RULE}">
<tr><td style="background:{NAVY};padding:18px 24px;font:700 18px Georgia,serif;color:#fff">ZoningTrack</td></tr>
<tr><td style="padding:24px">
  <div style="font:700 22px/1.3 Georgia,serif;color:{INK}">{e(title)}</div>
  <div style="font:14px/1.55 Arial,sans-serif;color:{SOFT};margin:8px 0 6px">{intro}</div>
  <table width="100%" cellpadding="0" cellspacing="0">{body}</table>
</td></tr>
<tr><td style="padding:16px 24px;border-top:1px solid {RULE};font:12px/1.6 Arial,sans-serif;color:{SOFT}">{footer}</td></tr>
</table></td></tr></table></body></html>"""


def footer(token, what):
    unsub = f"{SITE}/unsubscribe?t={token}&w={what}" if token else f"{SITE}/dashboard"
    return (f'From township and county agendas, minutes and filings across Pennsylvania. '
            f'<a href="{SITE}/dashboard" style="color:{NAVY}">Open the dashboard</a> to manage alerts. '
            f'<a href="{unsub}" style="color:{SOFT}">Unsubscribe from these emails</a>.')


# Until Seth says to go live, every email goes only to the owner (members note "(owner)").
# To open emails to all members later: set EMAILS_LIVE=yes in .github/workflows/notify.yml.
LIVE = os.environ.get("EMAILS_LIVE", "").strip().lower() == "yes"
OWNER = set()
# Before launch, the weekly digest also goes to these members (sha256 of their emails; Seth approved Dec 4, 2026).
# Tests and alerts still go to the owner only.
DIGEST_ALSO = {"8cee59bb01179abc8441dffb72d7dcd8e17730bb0ee83129343cab693eab0cc3",   # Summit Realty Advisors member
               "75a70b0ffc526998adbe6e8f36e242f01b3bfa354d5708431383ea2067dddfc9",   # member added Nov 12 (gets it once he has signed in)
               "0faa0a8c0c4a3604fa91d58b43520a744c08cde04a55a70e1eec9a8bb68110a1"}   # Bennett Williams trial user (Seth approved Dec 9, 2026)


def send(to, subject, body_html, token=None, what="all", also=()):
    import hashlib
    h = hashlib.sha256(to.strip().lower().encode()).hexdigest()
    if not LIVE and h not in OWNER and h not in also:
        print("  held (owner-only mode)"); return False
    if not KEY:
        return False
    headers = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "User-Agent": "zoningtrack-notify"}
    payload = {"from": FROM, "to": [to], "subject": subject, "html": body_html, "reply_to": "hello@zoningtrack.com"}
    if token:
        payload["headers"] = {"List-Unsubscribe": f"<{SITE}/unsubscribe?t={token}&w={what}>"}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(payload).encode(), headers=headers)
    try:
        urllib.request.urlopen(req, timeout=30).read(); return True
    except Exception as ex:
        print("  send failed:", str(ex)[:120]); return False


# ---------- alerts ----------
def alerts(conn):
    rows = load(conn)
    recent = [r for r in rows if r["last_seen"] and r["last_seen"] >= TODAY - timedelta(days=RECENT_DAYS)]
    people = {uid: (email, on, tok) for uid, email, on, tok in recipients(conn, "alerts")}
    searches = conn.execute("select id, user_id, name, filters, alert from saved_searches where alert <> 'off'").fetchall()
    stats = dict(searches=len(searches), emails=0, projects=0, baselined=0)
    for sid, uid, name, f, alert in searches:
        if uid not in people or not people[uid][1]:
            continue
        if alert == "weekly" and TODAY.weekday() != 0:
            continue
        sent = {p for (p,) in conn.execute("select pipeline_id from alert_sent where search_id = %s", (sid,))}
        hits = [r for r in recent if matches(r, f) and r["id"] not in sent]
        if not sent and not conn.execute("select exists (select 1 from alert_sent where search_id=%s)", (sid,)).fetchone()[0]:
            # first run for this search: what already matched when it was saved isn't news
            hits_all = [r["id"] for r in rows if matches(r, f)]
            with conn.cursor() as c:
                c.executemany("insert into alert_sent (search_id, pipeline_id) values (%s, %s) on conflict do nothing", [(sid, p) for p in hits_all])
            conn.commit(); stats["baselined"] += 1
            continue
        if not hits:
            continue
        hits.sort(key=lambda r: r["last_seen"], reverse=True)
        email, _, tok = people[uid]
        tok = token_for(conn, uid, tok)
        new = [r for r in hits if r["found_at"] and r["found_at"] >= datetime.now(timezone.utc) - timedelta(days=8)]
        body = "".join(card(r, "New" if r in new else "Update") for r in hits[:25])
        more = f'<tr><td style="padding:12px 0;font:13px Arial,sans-serif"><a href="{e(SITE + "/dashboard?" + urllib.parse.urlencode({"f": json.dumps(f)}))}" style="color:{NAVY}">See all {len(hits)} on the dashboard →</a></td></tr>' if len(hits) > 25 else ""
        subj = f"{len(hits)} new for “{name}”" if len(hits) > 1 else f"New for “{name}”: {hits[0]['name']}"
        doc = wrap(name, f"{len(hits)} project{'s' if len(hits) != 1 else ''} with new activity matching your saved search.", body + more, footer(tok, "alerts"))
        if send(email, subj[:140], doc, tok, "alerts"):
            stats["emails"] += 1
        with conn.cursor() as c:
            c.executemany("insert into alert_sent (search_id, pipeline_id) values (%s, %s) on conflict do nothing", [(sid, r["id"]) for r in hits])
            c.execute("update saved_searches set last_sent_at = now() where id = %s", (sid,))
        conn.commit(); stats["projects"] += len(hits)
    print(f"alerts: {stats} {'(dry run: no RESEND_API_KEY)' if not KEY else ''}")


# ---------- weekly digest ----------
BIG = GROUPS["commercial"] + GROUPS["industrial"] + ["multifamily", "residential subdivision"]


def digest_html(rows, token=None):
    week = TODAY - timedelta(days=7)
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    new = [r for r in rows if r["found_at"] and r["found_at"] >= cutoff and r["last_seen"] and r["last_seen"] >= TODAY - timedelta(days=RECENT_DAYS)
           and r["category"] not in ("residential minor", "property maintenance")]
    decided = [r for r in rows if r["status"] in ("approved", "denied", "withdrawn") and r["last_seen"] and r["last_seen"] >= week]
    def weight(r): return (r["category"] in BIG, float(r["square_feet"] or 0) + float(r["acres"] or 0) * 20000, r["last_seen"])
    top_new = sorted([r for r in new if r["category"] in BIG], key=weight, reverse=True)[:15]
    top_dec = sorted([r for r in decided if r["category"] in BIG], key=weight, reverse=True)[:10]
    counties = {}
    for r in new:
        counties[r["county"] or "Other"] = counties.get(r["county"] or "Other", 0) + 1
    ctext = ", ".join(f"{c} {n}" for c, n in sorted(counties.items(), key=lambda x: -x[1])[:6])
    by_cat = {k: sum(r["category"] in v for r in new) for k, v in GROUPS.items()}
    intro = (f"<b>{len(new):,} new projects</b> surfaced in Pennsylvania municipal records this week: "
             f"{by_cat['commercial']} commercial, {by_cat['industrial']} industrial, {by_cat['residential']} residential, "
             f"{by_cat['zoning']} zoning changes. {len(decided)} projects got a decision." + (f"<br>Most active: {e(ctext)}." if ctext else ""))
    sec = lambda t: f'<tr><td style="padding:22px 0 4px;font:700 12px Arial,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:{NAVY}">{t}</td></tr>'
    body = sec("Biggest new projects") + "".join(card(r, "New") for r in top_new)
    if top_dec:
        body += sec("Decisions this week") + "".join(card(r, (r["status"] or "").title()) for r in top_dec)
    body += f'<tr><td style="padding:18px 0 0;font:14px Arial,sans-serif"><a href="{SITE}/dashboard" style="color:{NAVY};font-weight:600">See everything on the dashboard →</a></td></tr>'
    title = f"Pennsylvania development, week of {week.strftime('%b %-d')}"
    return title, wrap(title, intro, body, footer(token, "digest")), len(new)


def digest(conn, preview=False, owner_only=False, corrected=False):
    rows = load(conn)
    if preview:
        title, doc, n = digest_v2_html(rows)
        os.makedirs("out", exist_ok=True)
        open("out/digest_preview.html", "w").write(doc)
        print(f"preview written: {title} ({n} new projects)")
        return
    sent = skipped = 0
    people = recipients(conn, "digest")
    if owner_only:   # test send: only the owner's account (members note contains "owner")
        owner = {h for (h,) in conn.execute("select email_hash from members where note ilike '%(owner)%'")}
        import hashlib
        people = [p for p in people if hashlib.sha256(p[1].strip().lower().encode()).hexdigest() in owner]
    for uid, email, on, tok in people:
        if not on:
            skipped += 1; continue
        tok = token_for(conn, uid, tok); conn.commit()
        # Sectioned layout (Seth approved Dec 28, 2026); the older digest_html stays below for an easy revert
        note = ("<b>Corrected edition.</b> This replaces this morning's newsletter, now organized by property type so it's easier to scan."
                if corrected else "")
        title, doc, n = digest_v2_html(rows, tok, note)
        subj = f"ZoningTrack weekly: {n:,} new PA projects"
        sent += send(email, ("Corrected: " + subj) if corrected else subj, doc, tok, "digest", also=DIGEST_ALSO)
    print(f"digest: sent={sent} opted_out={skipped} {'(dry run: no RESEND_API_KEY)' if not KEY else ''}")


# ---------- weekly digest, sectioned layout (Dec 28 draft; sent only as an owner test until Seth approves) ----------
SECTIONS = [("Retail, restaurants & hospitality", ["retail", "restaurant", "hotel/hospitality"], "commercial"),
            ("Multifamily & residential", ["multifamily", "residential subdivision"], "residential"),
            ("Industrial, warehouse, data centers & energy", ["industrial/warehouse"], "industrial"),
            ("Office & medical", ["office", "medical"], "commercial"),
            ("Mixed-use & redevelopment", ["mixed-use", "redevelopment property"], "commercial"),
            ("Zoning changes", ["zoning text or map amendment"], "zoning")]
SHORT = {"Retail, restaurants & hospitality": "Retail", "Multifamily & residential": "Residential",
         "Industrial, warehouse, data centers & energy": "Industrial", "Office & medical": "Office/medical",
         "Mixed-use & redevelopment": "Mixed-use", "Zoning changes": "Zoning changes"}
# Paperwork, not a project: kept in the counts, left out of the top lists
PAPERWORK = re.compile(r"financial security|letter of credit|escrow|improvement (guarantee|security)|maintenance (guarantee|bond)"
                       r"|bond (release|reduction)|(security|guarantee) (release|reduction)|time extension|extension of time"
                       r"|request(s|ed)? (for )?(an )?extension|deadline extension", re.I)


def paperwork(r):
    return bool(PAPERWORK.search(" ".join(str(x or "") for x in [r["name"], r["request"]])))


def digest_v2_html(rows, token=None, note=""):
    week = TODAY - timedelta(days=7)
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    new = [r for r in rows if r["found_at"] and r["found_at"] >= cutoff and r["last_seen"] and r["last_seen"] >= TODAY - timedelta(days=RECENT_DAYS)
           and r["category"] not in ("residential minor", "property maintenance")]
    decided = [r for r in rows if r["status"] in ("approved", "denied", "withdrawn") and r["last_seen"] and r["last_seen"] >= week]
    def weight(r): return (float(r["square_feet"] or 0) + float(r["acres"] or 0) * 20000, r["last_seen"])
    counties = {}
    for r in new:
        counties[r["county"] or "Other"] = counties.get(r["county"] or "Other", 0) + 1
    ctext = ", ".join(f"{c} {n}" for c, n in sorted(counties.items(), key=lambda x: -x[1])[:6])
    counts = [(name, sum(r["category"] in cats for r in new)) for name, cats, _ in SECTIONS]
    glance = " &nbsp;·&nbsp; ".join(f"<b style='color:{INK}'>{SHORT[n]}</b> {c}" for n, c in counts)
    intro = ((f'<div style="margin:0 0 12px;padding:10px 12px;background:#FFF4D6;border:1px solid #f0d58a;font:13px/1.5 Arial,sans-serif;color:#7a5a00">{note}</div>' if note else "")
             + f"<b>{len(new):,} new projects</b> surfaced in Pennsylvania municipal records this week, and {len(decided)} got a decision."
             + (f"<br>Most active counties: {e(ctext)}." if ctext else "")
             + f'<div style="margin-top:12px;padding:10px 12px;background:#f4f6f8;border:1px solid {RULE};font:13px/1.7 Arial,sans-serif;color:{SOFT}">{glance}</div>')
    sec = lambda t, n: (f'<tr><td style="padding:26px 0 6px;border-bottom:2px solid {NAVY}">'
                        f'<span style="font:700 13px Arial,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:{NAVY}">{e(t)}</span>'
                        f'<span style="font:13px Arial,sans-serif;color:{SOFT}"> &nbsp;{n} new</span></td></tr>')
    more = lambda g, label: (f'<tr><td style="padding:10px 0 0;font:13px Arial,sans-serif"><a href="{e(SITE + "/dashboard?" + urllib.parse.urlencode({"f": json.dumps({"group": g, "range": "90"}, separators=(",", ":"))}))}" '
                             f'style="color:{NAVY};font-weight:600">See all {e(label)} on the dashboard &rarr;</a></td></tr>')
    body = ""
    for (name, cats, g), (_, n) in zip(SECTIONS, counts):
        top = sorted([r for r in new if r["category"] in cats and not paperwork(r)], key=weight, reverse=True)[:5]
        if not top:
            continue
        label = {"commercial": "commercial projects", "residential": "residential projects", "industrial": "industrial projects", "zoning": "zoning changes"}[g]
        body += sec(name, n) + "".join(card(r) for r in top) + more(g, label)
    top_dec = sorted([r for r in decided if r["category"] in BIG and not paperwork(r)], key=weight, reverse=True)[:8]
    if top_dec:
        body += sec("Decisions this week", len(decided)) + "".join(card(r, (r["status"] or "").title()) for r in top_dec)
    body += f'<tr><td style="padding:22px 0 0;font:14px Arial,sans-serif"><a href="{SITE}/dashboard" style="color:{NAVY};font-weight:600">Open the full dashboard &rarr;</a></td></tr>'
    title = f"Pennsylvania development, week of {week.strftime('%b %-d')}"
    return title, wrap(title, intro, body, footer(token, "digest")), len(new)


def digest_v2_test(conn):
    """Owner-only test send of the sectioned layout. Members keep getting the current digest."""
    import hashlib
    rows = load(conn)
    owner = {h for (h,) in conn.execute("select email_hash from members where note ilike '%(owner)%'")}
    sent = 0
    for uid, email, on, tok in recipients(conn, "digest"):
        if hashlib.sha256(email.strip().lower().encode()).hexdigest() not in owner:
            continue
        tok = token_for(conn, uid, tok); conn.commit()
        title, doc, n = digest_v2_html(rows, tok)
        sent += send(email, f"[Preview] ZoningTrack weekly: {n:,} new PA projects", doc, tok, "digest")
    print(f"digest v2 test: sent={sent}")


if __name__ == "__main__":
    conn = connect()
    OWNER.update(h for (h,) in conn.execute("select email_hash from members where note ilike '%(owner)%'"))
    mode = sys.argv[1] if len(sys.argv) > 1 else "alerts"
    {"alerts": alerts, "digest": digest, "preview": lambda c: digest(c, preview=True),
     "test-digest": lambda c: digest(c, owner_only=True), "test-digest-v2": digest_v2_test,
     "digest-corrected": lambda c: digest(c, corrected=True)}[mode](conn)
