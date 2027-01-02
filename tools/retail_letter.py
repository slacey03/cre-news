"""
Weekly retail update (Lehigh Valley + Pennsylvania headlines), unbranded, for the owner to copy into his own email.

Sections: proposed / in review, approved, openings-coming soon-closings, coming up (hearings), Lehigh Valley retail
news, around Pennsylvania (statewide retail headlines). Retail = retail + restaurant categories, plus mixed-use with a
retail/restaurant/commercial component.

Run: python tools/retail_letter.py [days]           -> writes retail_letter.html
     python tools/retail_letter.py [days] --send    -> also emails it to the owner's address only (OWNER_EMAIL)
"""
import html, json, os, re, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

DAYS = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 7
TODAY = dt.date.today()
SINCE = TODAY - dt.timedelta(days=DAYS)
LV = ("Lehigh", "Northampton")
NAVY, RULE, MUTED = "#1f3a5f", "#e3e7ec", "#5b6673"

RETAIL_RX = r"retail|restaurant|store|shop|commercial|drive.?thru|gas|fuel|convenience|wawa|sheetz|car wash|bank|grocery|pharmacy|cafe|coffee"
NEWS_RETAIL = re.compile(
    r"\b(retail|restaurant|store|stores|shopping (center|plaza)|plaza|mall|outlet|grocer|grocery|supermarket|drive-?thru|"
    r"fast.?food|fast.?casual|chain|franchise|first (pennsylvania|pa\.?) location|coming to|opens|opening|to open|"
    r"now open|grand opening|closing|to close|closes|location|wawa|sheetz|aldi|lidl|wegmans|giant|target|costco|"
    r"chick-fil-a|starbucks|dunkin|chipotle|culver|wendy|mcdonald|taco bell|car wash|dollar (general|tree)|"
    r"tractor supply|five below|tj ?maxx|ross|burlington|hobby lobby|trader joe|whole foods|planet fitness|pizza|"
    r"brewery|cafe|coffee|bakery|eatery|diner|steakhouse|burger|chicken)\b", re.I)
NEWS_SKIP = re.compile(r"real estate transactions|property transfers|deeds recorded|obituar|police|crash|arrest|"
                       r"lottery|recipe|review:|best .* in pa|weather|attorney|law (firm|office)|insurance agency|"
                       r"parking garage|\bgarage\b|apartments?\b|school|hospital", re.I)

OPEN_STAGES = re.compile(r"open|clos|construction|coming soon|hiring", re.I)
APPROVED = re.compile(r"approv|granted", re.I)


def esc(s):
    return html.escape(str(s or ""), quote=True)


def size_of(r):
    out = []
    if r.get("square_feet"):
        try: out.append(f"{int(float(r['square_feet'])):,} sf")
        except Exception: pass
    if r.get("acres"):
        try: out.append(f"{float(r['acres']):g} ac")
        except Exception: pass
    return " · ".join(out)


def link_of(r):
    tl = [t for t in (r.get("timeline") or []) if isinstance(t, dict) and t.get("url")]
    tl.sort(key=lambda t: str(t.get("date") or ""), reverse=True)
    if not tl:
        return None
    t = tl[0]
    return t.get("source_page") if "webapi." in t["url"] and t.get("source_page") else t["url"]


def next_meeting(r):
    fut = [t for t in (r.get("timeline") or []) if isinstance(t, dict) and t.get("date")
           and TODAY.isoformat() <= str(t["date"]) <= (TODAY + dt.timedelta(days=21)).isoformat() and t.get("kind") != "news"]
    fut.sort(key=lambda t: str(t["date"]))
    return fut[0] if fut else None


def fmt_date(d):
    try:
        d = dt.date.fromisoformat(str(d)[:10]); return d.strftime("%a, %b ") + str(d.day)
    except Exception:
        return str(d or "")


def item(title, where, meta, text, url=None):
    t = f'<a href="{esc(url)}" style="color:{NAVY};text-decoration:none">{esc(title)}</a>' if url else esc(title)
    sub = " · ".join(x for x in [where, meta] if x)
    return (f'<tr><td style="padding:10px 0;border-bottom:1px solid {RULE}">'
            f'<div style="font:600 15px Arial,sans-serif;color:{NAVY}">{t}</div>'
            f'<div style="font:12px Arial,sans-serif;color:{MUTED};margin:2px 0 4px">{esc(sub)}</div>'
            f'<div style="font:14px/1.45 Arial,sans-serif;color:#222">{esc(text)}</div></td></tr>')


def section(title, rows):
    if not rows:
        return ""
    return (f'<tr><td style="padding:22px 0 4px;font:700 13px Arial,sans-serif;letter-spacing:.06em;'
            f'text-transform:uppercase;color:{NAVY};border-bottom:2px solid {NAVY}">{esc(title)}</td></tr>' + "".join(rows))


def main():
    c = connect()
    cur = c.cursor()
    cur.execute(f"""select id, name, municipality, county, category, use, stage, outcome, status, square_feet, acres,
                           request, first_seen, last_seen, timeline
                      from pipeline
                     where string_to_array(county, '/') && %s::text[]
                       and (category in ('retail','restaurant')
                            or (category = 'mixed-use' and coalesce(use,'') || ' ' || coalesce(request,'') ~* %s))""",
                (list(LV), RETAIL_RX))
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]

    # one entry per project name + town (the same opening can arrive from two sources)
    seen, recent = set(), []
    for r in sorted(rows, key=lambda r: (str(r["last_seen"] or ""), float(r["square_feet"] or 0)), reverse=True):
        if not r["last_seen"] or str(r["last_seen"]) < SINCE.isoformat():
            continue
        k = (re.sub(r"\W+", "", (r["name"] or "").lower())[:30], r["municipality"])
        if k in seen:
            continue
        seen.add(k); recent.append(r)

    def where(r):
        return r["municipality"] or ""

    def meta(r):
        return " · ".join(x for x in [(r["category"] or "").title(), size_of(r), r["stage"] or ""] if x)

    def text(r):
        return (r["request"] or r["use"] or "")[:260]

    proposed, approved, storefront = [], [], []
    for r in recent:
        st = f"{r['stage'] or ''} {r['outcome'] or ''}"
        if OPEN_STAGES.search(r["stage"] or ""):
            storefront.append(r)
        elif APPROVED.search(st):
            approved.append(r)
        else:
            proposed.append(r)
    big = lambda r: -(float(r["square_feet"] or 0) + 20000 * float(r["acres"] or 0))
    proposed.sort(key=big); approved.sort(key=big)

    upcoming = []
    for r in rows:
        m = next_meeting(r)
        if m and (r["status"] or "active") not in ("completed", "withdrawn", "denied"):
            upcoming.append((str(m["date"]), r, m))
    upcoming.sort(key=lambda x: x[0])
    up_seen, up_rows = set(), []
    for d, r, m in upcoming:
        if r["name"] in up_seen: continue
        up_seen.add(r["name"])
        up_rows.append(item(r["name"], where(r), fmt_date(d) + (f" · {m.get('board')}" if m.get("board") else ""),
                            text(r), m.get("url") or link_of(r)))

    cur.execute("select data from news_articles where published_ts > extract(epoch from now() - %s::interval) "
                "order by (data->>'rank_score')::float desc nulls last", (f"{DAYS} days",))
    news = [r[0] for r in cur.fetchall()]
    lv_news, pa_news, titles, word_sets = [], [], set(), []
    STOP = set("the a an and of in to for at on with new is its this pa pa. pennsylvania county lehigh valley".split())
    words = lambda x: {w for w in re.findall(r"[a-z0-9']+", x.lower()) if w not in STOP and len(w) > 2}
    listed = [words(r["name"] or "") for r in proposed + approved + storefront]
    GENERIC = {"convenience", "store", "restaurant", "retail", "subdivision", "land", "development", "proposed", "shopping",
               "center", "plaza", "personal", "vehicle", "food", "fuel", "with", "former"}
    keys = set()
    for r in proposed + approved + storefront:
        for w in re.findall(r"[a-z0-9']+", (r["name"] or "").lower()):
            if len(w) >= 4 and w not in GENERIC and w not in STOP and not w.isdigit():
                keys.add(w); break
    listed_urls = {t.get("url") for r in proposed + approved + storefront for t in (r.get("timeline") or [])
                   if isinstance(t, dict) and t.get("url")}
    listed_ids = {str(t.get("document_id"))[5:] for r in proposed + approved + storefront for t in (r.get("timeline") or [])
                  if isinstance(t, dict) and str(t.get("document_id") or "").startswith("news:")}
    listed_text = [f"{r['name']} {r['request'] or ''}".lower() for r in proposed + approved + storefront]
    for n in news:
        t = (n.get("title") or "").split(" - ")[0].strip()
        blob = f"{t} {n.get('summary') or ''}"
        key = re.sub(r"\W+", "", t.lower())[:50]
        if not t or key in titles or NEWS_SKIP.search(blob) or not NEWS_RETAIL.search(blob):
            continue
        ws = words(t)
        if any(len(ws & o) >= max(3, 0.5 * min(len(ws), len(o))) for o in word_sets):
            continue
        titles.add(key); word_sets.append(ws)
        src = n.get("outlet") or n.get("source") or n.get("domain") or ""
        src = src.replace("Google News: ", "").split(" \"")[0]
        place = n.get("place") or ", ".join(n.get("counties") or [])
        entry = (t, place, src, n.get("link"))
        if any(cty in LV for cty in (n.get("counties") or [])):
            low = blob.lower()
            if n.get("link") in listed_urls or n.get("id") in listed_ids:
                continue
            if any(re.search(r"\b" + re.escape(k) + r"\b", low) for k in keys) or \
               any(len(words(blob) & words(lt)) >= 5 for lt in listed_text):
                continue   # already in the project sections above
            lv_news.append(entry)
        else:
            pa_news.append((t, "", src, n.get("link")))   # statewide items: the source is enough

    def news_rows(lst, k):
        return [f'<tr><td style="padding:8px 0;border-bottom:1px solid {RULE};font:14px/1.4 Arial,sans-serif">'
                f'<a href="{esc(u)}" style="color:{NAVY};text-decoration:none;font-weight:600">{esc(t)}</a>'
                f'<div style="font:12px Arial,sans-serif;color:{MUTED}">{esc(" · ".join(x for x in [p, s] if x))}</div></td></tr>'
                for t, p, s, u in lst[:k]]

    body = "".join([
        section("New retail proposals", [item(r["name"], where(r), meta(r), text(r), link_of(r)) for r in proposed[:8]]),
        section("Approved", [item(r["name"], where(r), meta(r), text(r), link_of(r)) for r in approved[:8]]),
        section("Openings, coming soon & closings", [item(r["name"], where(r), meta(r), text(r), link_of(r)) for r in storefront[:10]]),
        section("Coming up at local boards", up_rows[:8]),
        section("Lehigh Valley retail in the news", news_rows(lv_news, 6)),
        section("Around Pennsylvania", news_rows(pa_news, 6)),
    ])
    week = TODAY - dt.timedelta(days=TODAY.weekday())   # this Monday
    title = f"Lehigh Valley Retail Update — Week of {week.strftime('%B')} {week.day}, {week.year}"
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{esc(title)}</title></head>
<body style="margin:0;background:#ffffff">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:20px 12px">
<table width="640" cellpadding="0" cellspacing="0" style="max-width:640px">
<tr><td style="font:700 22px Arial,sans-serif;color:{NAVY};padding-bottom:4px">{esc(title)}</td></tr>
<tr><td style="font:14px/1.5 Arial,sans-serif;color:#222;padding:8px 0 4px">
[Add a short personal note here.] Here's a quick look at retail and restaurant activity across the Lehigh Valley this
week, from local planning and zoning agendas, plus a few retail headlines from around Pennsylvania.</td></tr>
{body}
<tr><td style="font:14px/1.5 Arial,sans-serif;color:#222;padding:22px 0 0">
If any of these sites or projects are on your radar, I'm happy to talk through them.</td></tr>
</table></td></tr></table></body></html>"""
    with open("retail_letter.html", "w") as f:
        f.write(doc)
    counts = dict(proposed=len(proposed), approved=len(approved), storefront=len(storefront),
                  upcoming=len(up_rows), lv_news=len(lv_news), pa_news=len(pa_news))
    print("retail_letter:", counts)

    if "--send" in sys.argv:
        # the owner's own sign-in address, read at send time (never written to the repo or logs)
        to = os.environ.get("OWNER_EMAIL", "").strip()
        if not to:
            cur.execute("""select u.email from auth.users u join members m
                             on m.email_hash = encode(sha256(convert_to(lower(u.email), 'UTF8')), 'hex')
                           where m.note ilike '%%(owner)%%' order by u.created_at limit 1""")
            row = cur.fetchone()
            to = (row[0] if row and not isinstance(row, dict) else (row or {}).get("email", "")) or ""
        key = os.environ.get("RESEND_API_KEY", "").strip()
        if to and key:
            import urllib.request, urllib.error
            payload = {"from": os.environ.get("MAIL_FROM", "alerts@zoningtrack.com"), "to": [to],
                       "subject": "[Your copy to forward] " + title, "html": doc}
            req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(payload).encode(),
                                         headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                                  "User-Agent": "zoningtrack-retail-letter/1.0"})
            try:
                urllib.request.urlopen(req, timeout=30).read()
            except urllib.error.HTTPError as e:   # say why, without the address
                sys.exit(f"retail_letter: send failed {e.code}: {e.read()[:300]!r}")
            print("retail_letter: sent to owner")
        else:
            print("retail_letter: not sent (OWNER_EMAIL or RESEND_API_KEY missing)")


if __name__ == "__main__":
    main()
