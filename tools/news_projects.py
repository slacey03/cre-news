"""Turn development news stories into project mentions (they join the dashboard like DEP filings do).

For each development story in articles.json not read before:
  1. find the article's real address (Google News links are decoded),
  2. read the page politely (robots.txt respected, a few seconds between requests to one site, our own user agent),
     falling back to the headline and summary when the page is blocked or paywalled,
  3. ask the AI for the specific Pennsylvania projects the story describes (name, address only if stated, town, county,
     developer, use, size, stage),
  4. save them to news_mentions; tools/link_projects.py folds them into projects ("source: news").

  python tools/news_projects.py            # daily: new stories, up to MAX_READS
  MAX_READS=900 python tools/news_projects.py   # one-time backlog

Only the AI step costs money (Claude Haiku, about half a cent a story).
"""
import hashlib, json, os, re, sys, time, urllib.parse, urllib.robotparser
from datetime import date

import requests
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

ROOT = os.path.join(os.path.dirname(__file__), "..")
MAX_READS = int(os.environ.get("MAX_READS", "80"))
MODEL = os.environ.get("NEWS_MODEL", "claude-haiku-4-5")
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com/about)"
SLOW = {"wfmz.com": 12}           # seconds between requests for sites that have rate-limited us
DEV = re.compile(r"propos|plan|zon|develop|warehouse|apartment|townho|subdivi|build|construct|approv|site|acre|square|retail|"
                 r"store|restaurant|drive-thru|sheetz|wawa|hotel|data cent|storage|mixed-use|groundbreak|demoli|redevelop|"
                 r"commission|supervisors|council|hearing|rezon|sketch|land development|coming|opening|eyes|seeks", re.I)

SCHEMA = {
    "type": "object",
    "properties": {"projects": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string", "description": "Short project name, e.g. 'Sheetz', 'Sunset Orchards', 'Warehouse at 123 Main St'"},
        "address": {"type": "string", "description": "Street address or parcel location exactly as stated; empty if the story gives none"},
        "municipality": {"type": "string", "description": "Township, borough or city in Pennsylvania, e.g. 'Upper Macungie Township'"},
        "county": {"type": "string", "description": "County name without the word County"},
        "developer": {"type": "string"},
        "use": {"type": "string", "description": "What would be built or opened"},
        "category": {"type": "string", "description": "One of: retail, restaurant, office, medical, hotel/hospitality, industrial/warehouse, "
                     "multifamily, mixed-use, residential subdivision, institutional, agricultural, infrastructure/utility, "
                     "zoning text or map amendment, other"},
        "stage": {"type": "string", "description": "One of: sketch/concept, preliminary plan, final plan, plan approved, hearing scheduled, "
                  "hearing continued, decision granted, decision denied, withdrawn, extension/time request, ordinance/rezoning, "
                  "under construction, opened, other"},
        "acres": {"type": "number"}, "square_feet": {"type": "number"}, "units": {"type": "number"},
        "summary": {"type": "string", "description": "One sentence: what happened in this story"}},
        "required": ["name", "municipality", "county", "category", "stage", "summary"]}}},
    "required": ["projects"]}
PROMPT = ("Below is a Pennsylvania news story. List each specific real-estate development, land use or zoning project it describes "
          "in Pennsylvania (a proposed or approved building, subdivision, store, warehouse, rezoning of a named site, etc.). "
          "Skip general trends, statewide policy, projects outside Pennsylvania and stories with no specific site. "
          "Only fill in facts the story states; leave a field out (never write 'unknown') rather than guess. "
          "Use the full street address when the story gives one. Return an empty list if there are none.\n\n"
          "Outlet: {outlet}\nDate: {date}\nHeadline: {title}\n\n{text}")


def setup(conn):
    conn.execute("""
      create table if not exists news_reads (
        article_id text primary key, url text, outlet text, read_at timestamptz default now(), how text, chars int, n int);
      create table if not exists news_mentions (
        id text primary key, article_id text, outlet text, title text, url text, published date,
        name text, address text, municipality text, county text, developer text, use text, category text, stage text,
        acres numeric, square_feet numeric, units numeric, summary text, created_at timestamptz default now());
      alter table news_reads enable row level security;
      alter table news_mentions enable row level security;""")
    # stories we couldn't open (link not resolved) get another try
    conn.execute("delete from news_mentions where article_id in (select article_id from news_reads where how = 'headline (no-url)')")
    conn.execute("delete from news_reads where how = 'headline (no-url)'")
    for col in ("address", "municipality", "county", "developer", "use"):
        conn.execute(f"update news_mentions set {col} = null where {col} ~* '^\\s*<?\\s*(unknown|n/?a|none|not (stated|specified|given|provided))\\s*>?\\s*$'")
    conn.commit()


_robots, _last = {}, {}


def allowed(url):
    host = urllib.parse.urlparse(url).netloc
    if host not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(f"https://{host}/robots.txt", headers={"User-Agent": UA}, timeout=15)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception:
            rp.parse([])
        _robots[host] = rp
    return _robots[host].can_fetch(UA, url)


def polite_get(url):
    host = urllib.parse.urlparse(url).netloc.removeprefix("www.")
    wait = SLOW.get(host, 3) - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.time()
    return requests.get(url, headers={"User-Agent": UA}, timeout=25)


def real_url(link):
    if "news.google.com" not in link:
        return link
    try:
        from googlenewsdecoder import gnewsdecoder
        d = gnewsdecoder(link, interval=1)
        return d.get("decoded_url") if (d.get("status") or d.get("success")) else None
    except Exception:
        return None


def article_text(url):
    """(text, how): the story's text when we may read it, else (None, reason)."""
    if not url:
        return None, "no-url"
    if not allowed(url):
        return None, "robots"
    try:
        r = polite_get(url)
    except Exception:
        return None, "error"
    if r.status_code != 200:
        return None, f"http-{r.status_code}"
    import trafilatura
    text = trafilatura.extract(r.text, include_comments=False, include_tables=False) or ""
    return (text[:12000], "page") if len(text) > 400 else (None, "short")


BLANK = re.compile(r"^\s*(<?\s*(unknown|n/?a|none|not (stated|specified|given|provided)|unspecified)\s*>?|-)?\s*$", re.I)


def clean(v):
    """Empty for blanks and placeholders the model sometimes writes ('<UNKNOWN>', 'N/A', 'not stated')."""
    if isinstance(v, str):
        v = v.strip()
        return None if BLANK.match(v) else v
    return v if v not in (0, None) else None


def extract(client, a, text):
    msg = client.messages.create(
        model=MODEL, max_tokens=1500,
        tools=[{"name": "report", "description": "Report the projects in the story", "input_schema": SCHEMA}],
        tool_choice={"type": "tool", "name": "report"},
        messages=[{"role": "user", "content": PROMPT.format(outlet=a.get("outlet") or a.get("source"), date=(a.get("published") or "")[:10],
                                                            title=a["title"], text=text)}])
    out = next((b.input for b in msg.content if b.type == "tool_use"), {}) or {}
    projects = [{k: clean(v) for k, v in p.items()} for p in (out.get("projects") or []) if isinstance(p, dict)]
    return [p for p in projects if p.get("name") and (p.get("municipality") or p.get("county"))], msg.usage


def main():
    import anthropic
    client = anthropic.Anthropic()
    conn = connect()
    setup(conn)
    done = {r[0] for r in conn.execute("select article_id from news_reads")}
    arts = [r[0] for r in conn.execute("select data from news_articles")]
    todo = [a for a in arts if a.get("id") not in done and DEV.search(a["title"] + " " + (a.get("summary") or ""))]
    todo.sort(key=lambda a: a.get("published") or "", reverse=True)
    print(f"{len(todo)} development stories not read yet; reading up to {MAX_READS}")
    tin = tout = nproj = pages = 0
    for a in todo[:MAX_READS]:
        url = real_url(a["link"])
        text, how = article_text(url)
        if not text:
            text = f"{a['title']}\n\n{a.get('summary') or ''}"
        else:
            pages += 1
        try:
            projects, usage = extract(client, a, text)
        except Exception as ex:
            print("  AI error:", str(ex)[:120])
            if "401" in str(ex) or "403" in str(ex) or "authentication" in str(ex).lower():
                sys.exit("::error::Anthropic rejected the API key; stopping (see the AI key check step)")
            time.sleep(5); continue
        tin += usage.input_tokens; tout += usage.output_tokens
        pub = (a.get("published") or "")[:10] or None
        with conn.cursor() as c:
            for i, p in enumerate(projects):
                pid = hashlib.md5(f"{a['id']}|{i}|{p.get('name')}".encode()).hexdigest()[:16]
                c.execute("""insert into news_mentions (id, article_id, outlet, title, url, published, name, address, municipality, county,
                               developer, use, category, stage, acres, square_feet, units, summary)
                             values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (id) do nothing""",
                          (pid, a["id"], a.get("outlet") or a.get("source"), a["title"], url or a["link"], pub, p.get("name"),
                           p.get("address") or None, p.get("municipality"), (p.get("county") or "").replace(" County", "") or None,
                           p.get("developer") or None, p.get("use") or None, p.get("category"), p.get("stage"), p.get("acres"),
                           p.get("square_feet"), p.get("units"), p.get("summary")))
            c.execute("insert into news_reads (article_id, url, outlet, how, chars, n) values (%s,%s,%s,%s,%s,%s) on conflict do nothing",
                      (a["id"], url, a.get("outlet") or a.get("source"), "page" if how == "page" else f"headline ({how})", len(text), len(projects)))
        conn.commit()
        nproj += len(projects)
    cost = tin / 1e6 * 1.0 + tout / 1e6 * 5.0
    print(f"read {min(len(todo), MAX_READS)} stories ({pages} full pages), found {nproj} projects; "
          f"tokens in={tin} out={tout} cost=${cost:.2f}")
    conn.execute("""create table if not exists news_runs (run_at timestamptz default now(), stories int, projects int, cost numeric);
                    alter table news_runs enable row level security;""")
    conn.execute("insert into news_runs (stories, projects, cost) values (%s,%s,%s)", (min(len(todo), MAX_READS), nproj, round(cost, 4)))
    conn.commit()


if __name__ == "__main__":
    main()
