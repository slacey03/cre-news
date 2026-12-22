"""
Link project mentions (one row per document in `projects`) into one record per real project (`pipeline`).

Within each municipality, two mentions are the same project when they share
  - a file / case / plan number (normalized), or
  - a tax parcel number, or
  - a street address (house number + street name), or
  - the same distinctive project name (after removing words like 'preliminary', 'plan', 'land development').
Each pipeline record carries the best-known details, a cleaned category, the current stage, and a timeline.
Rebuilt from scratch on every run (deterministic ids), so it is always consistent with `projects`.
"""
import hashlib, json, os, re, sys
from collections import Counter, defaultdict

STREET_SUFFIX = r"(street|st|road|rd|avenue|ave|av|boulevard|blvd|drive|dr|lane|ln|pike|highway|hwy|court|ct|circle|cir|place|pl|way|terrace|ter|parkway|pkwy|trail|tr|alley|aly)"
DIRECTIONS = {"n": "n", "north": "n", "s": "s", "south": "s", "e": "e", "east": "e", "w": "w", "west": "w"}
NAME_NOISE = set("""the a an of and for at on in to plan plans preliminary final prelim sketch amended revised land development
    subdivision lot line adjustment minor major waiver waivers request requests review variance variances special exception
    conditional use appeal hearing application app update status rfp project proposed proposal approval approve
    extension time sidewalk curb postponement llc inc co corp lp company resubmission resubmittal resubmitted tentative prd
    public agreement agreements bond release performance financial security escrow modification modifications""".split())
GENERIC_NAMES = {"zoning ordinance amendment", "ordinance amendment", "zoning amendment", "saldo amendment", "comprehensive plan",
                 "zoning text amendment", "text amendment", "ordinance", "budget"}
CATEGORY_FIX = {"zoning text amendment": "zoning text or map amendment"}
CATEGORY_RULES = [  # (regex over name/use/request, category) applied when the model said 'other' or nothing
    (r"certificate of appropriateness|\bhbdo\b|historic", "historic review"),
    (r"\brfp\b|redevelopment authority|preferred developer|authority[- ]owned|blighted|vacant property", "redevelopment property"),
    (r"data center|warehouse|distribution|logistics|self[- ]storage|flex|manufactur|industrial|truck terminal", "industrial/warehouse"),
    (r"apartment|townhouse|townhome|multi-?family|dwelling units|senior living|\bunits\b", "multifamily"),
    (r"restaurant|coffee|brew|pizza|cafe|café|diner|wawa|sheetz|drive-?thru", "restaurant"),
    (r"medical|hospital|clinic|dental|st\.? luke|lvhn|urgent care|physician", "medical"),
    (r"hotel|motel|banquet|event venue|wedding", "hotel/hospitality"),
    (r"retail|store|shop|plaza|shopping center|auto sales|car wash|gas station|bank|dollar|tire|convenience", "retail"),
    (r"\boffice\b", "office"),
    (r"church|school|library|fire (company|station)|firehouse|municipal building|zoo|public park|park (and|&) rec|playground|cemetery", "institutional"),
    (r"farm|agricultur|preservation easement|stable|riding", "agricultural"),
    (r"sewer|sewage|water main|stormwater|pump station|utility|ugi|ppl|cell tower|telecommunication|solar", "infrastructure/utility"),
    (r"\blots?\b|subdivision|single[- ]family", "residential subdivision"),
    (r"rezon|zoning map|zoning (text|ordinance)|ordinance (no\.?|amend)|amendment to the zoning", "zoning text or map amendment"),
]
STAGE_RANK = {"sketch/concept": 1, "ordinance/rezoning": 1, "preliminary plan": 2, "hearing scheduled": 2, "hearing continued": 3,
              "final plan": 4, "extension/time request": 5, "plan approved": 6, "decision granted": 6, "decision denied": 6,
              "withdrawn": 6, "recorded": 7, "zoning permit issued": 7}


FUTURE_CAP = str(__import__("datetime").date.today() + __import__("datetime").timedelta(days=180))


def addr_title(a):
    """Title-case an address but keep ordinals lowercase (47th, not 47Th)."""
    return re.sub(r"\b(\d+)(St|Nd|Rd|Th)\b", lambda m: m.group(1) + m.group(2).lower(), (a or "").title())

def norm_plan(s):
    s = re.sub(r"[^A-Z0-9]", "", (s or "").upper())
    return s if len(s) >= 3 and not s.isdigit() or len(s) >= 5 else None


def plan_keys(s):
    parts = re.split(r"\s*(?:/|;|,| and | & )\s*", s or "")
    return {k for k in (norm_plan(p) for p in parts) if k}


def parcel_keys(s):
    parts = re.split(r"\s*(?:,|;|&| and )\s*", s or "")
    out = set()
    for p in parts:
        k = re.sub(r"[^A-Z0-9]", "", p.upper())
        if len(k) >= 6 and re.search(r"\d", k):
            out.add(k)
    return out


def addr_keys(address, name=None):
    """House number + street name, ignoring street type and direction: '1035 W Turner Street' / '1035 Turner St' ->
    '1035 turner'; 'Route 378' -> '3507 route 378'. The address field may omit the street type; inside a project
    name we require one, so 'OS-104 Conservation Easement' is not mistaken for an address."""
    out = set()
    word = r"(?:(?:north|south|east|west|[nsew])\.?\s+)?(?:(?:st|saint|mt|mount)\.?\s+)?((?:route|rt\.?|sr|state route|pa)\s*\d+[a-z]?|[a-z][a-z0-9'.]*|\d+(?:st|nd|rd|th))"
    for t, need_suffix in ((address, False), (name, True)):
        if not t:
            continue
        rx = r"(?<![-\d])\b(\d{1,6})(?:\s*[-–]\s*\d{1,6})?[a-z]?\s+" + word + (r"(?:\s+[a-z'.]+){0,2}?\s+" + STREET_SUFFIX + r"\b" if need_suffix else "")
        for m in re.finditer(rx, t.lower()):
            street = re.sub(r"[^a-z0-9 ]", "", m.group(2)).replace("rt ", "route ").replace("state route", "route").replace("sr", "route", 1) if re.match(r"(rt|sr|state route|pa)\b", m.group(2)) else re.sub(r"[^a-z0-9]", "", m.group(2))
            street = re.sub(r"^(route|pa)\s*", "route ", street)
            if street in ("the", "a", "and", "of", "to") or len(street) < 2:
                continue
            out.add(f"{m.group(1)} {street}")
    return out


def name_key(name):
    t = re.sub(r"[’‘'`]", "", (name or "").lower())          # "Raising Cane's" = "Raising Canes"
    t = re.sub(r"#\s*[a-z]{0,3}[\d][\w-]*|\b[a-z]{0,3}\d+[-/]\d+\b", " ", t)   # case numbers: #C1290, CU #26-08, 2026-14
    t = re.sub(r"\([^)]*\)", " ", t)                        # parentheticals: (Preliminary), (Tentative Plan PRD)
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    toks = [w for w in t.split() if w not in NAME_NOISE and not re.fullmatch(r"(phase|ph)?", w)]
    k = " ".join(toks)
    if len(k) < 5 or k in GENERIC_NAMES or not re.search(r"[a-z]{3}", k):
        return None
    return k


def _same_projects():
    """registry/same_project.json -> {(municipality_key, name_key): (group number, name, address)}"""
    try:
        d = json.load(open(os.path.join(os.path.dirname(__file__), "..", "registry", "same_project.json")))
    except FileNotFoundError:
        return {}
    out = {}
    for i, g in enumerate(d.get("groups", [])):
        for n in g["names"]:
            out[(g["municipality"], re.sub(r"[^a-z0-9]+", " ", n.lower()).strip())] = (i, g.get("name"), g.get("address"))
    return out


SAME = _same_projects()


REGISTRIES = [os.path.join(os.path.dirname(__file__), "..", "registry", f) for f in ("lehigh_valley.json", "berks.json", "southeast.json", "pa.json")]
REGISTRY = REGISTRIES[0]
# regional bodies whose documents cover many towns -> the counties those towns can be in
PA_COUNTIES = set("""adams allegheny armstrong beaver bedford berks blair bradford bucks butler cambria cameron carbon centre chester
clarion clearfield clinton columbia crawford cumberland dauphin delaware elk erie fayette forest franklin fulton greene huntingdon
indiana jefferson juniata lackawanna lancaster lawrence lebanon lehigh luzerne lycoming mckean mercer mifflin monroe montgomery
montour northampton northumberland perry philadelphia pike potter schuylkill snyder somerset sullivan susquehanna tioga union
venango warren washington wayne westmoreland wyoming york""".split())

REGIONAL_COUNTIES = {"lvpc": ("lehigh", "northampton"), "lehigh-county": ("lehigh",), "northampton-county": ("northampton",),
                     "bcpc": ("berks",), "berks-county": ("berks",), "cumberland-county-reviews": ("cumberland",),
                     # county planning commissions statewide (key: <county>-county)
                     **{f"{c}-county": (c,) for c in ("adams allegheny armstrong beaver bedford blair bradford bucks butler cambria "
                        "cameron carbon centre chester clarion clearfield clinton columbia crawford cumberland dauphin delaware elk erie "
                        "fayette forest franklin fulton greene huntingdon indiana jefferson juniata lackawanna lancaster lawrence lebanon "
                        "luzerne lycoming mckean mercer mifflin monroe montgomery montour northumberland perry philadelphia pike potter "
                        "schuylkill snyder somerset sullivan susquehanna tioga union venango warren washington wayne westmoreland "
                        "wyoming york").split()}}


def load_registry():
    out = []
    for f in REGISTRIES:
        if os.path.exists(f):
            rows = json.load(open(f))
            if f.endswith("pa.json"):   # statewide list: lower priority when a bare town name is ambiguous
                for m in rows:
                    m["_statewide"] = True
            out += rows
    return out


def muni_resolver():
    """Map a free-text municipality ('Lower Macungie Township', 'Washington Twp., Northampton County') to a registry key."""
    reg = [m for m in load_registry() if m.get("type") not in ("county", "regional")]
    def norm(t):
        t = (t or "").lower()
        t = re.sub(r"\b(township|twp|borough|boro|city of|city|county|co|pa|pennsylvania|of the)\b\.?", " ", t)
        return " ".join(re.sub(r"[^a-z ]", " ", t).split())
    by = defaultdict(list)
    bare = defaultdict(list)  # 'washington' -> every Washington Township, whatever county
    for m in reg:
        by[norm(m["name"])].append(m)
        bare[norm(re.sub(r"\(.*?\)", " ", m["name"]))].append(m)
    def resolve(text, counties=None):
        if not text:
            return None
        t = text.lower()
        head = norm(re.split(r"[,(;]", text)[0])
        exact = {id(m): m for m in (by.get(head) or []) + (bare.get(head) or [])}   # 'Hanover Township (Northampton)' too
        cands = list(exact.values()) or [m for k, ms in by.items() for m in ms if k and re.search(rf"\b{re.escape(k)}\b", norm(text))]
        if counties:  # a county planning commission's report only covers its own county
            inc = lambda m: any(c in (m.get("county") or "").lower() for c in counties)
            cands = [m for m in cands if inc(m)]
            if not cands:  # only when the county leaves exactly one town of that name
                b = [m for m in bare.get(head, []) if inc(m)]
                cands = b if len(b) == 1 else []
        if not cands:
            return None
        if len(cands) > 1:
            kind = "township" if re.search(r"\b(township|twp)\b", t) else "borough" if re.search(r"\b(borough|boro)\b", t) \
                else "city" if re.search(r"\bcity\b", t) else None
            if kind:
                cands = [m for m in cands if m.get("type") == kind] or cands
            cty = [m for m in cands if (m.get("county") or "").lower() in t]
            cands = cty or cands
            if not cty and not counties:   # no county to go on: keep to our core regions over same-named towns statewide
                cands = [m for m in cands if not m.get("_statewide")] or cands
            # prefer the longest name match ('lower macungie' over 'macungie')
            cands.sort(key=lambda m: -len(norm(m["name"])))
        return cands[0]
    return resolve, {m["key"]: m for m in reg}


# Chains and national tenants: mentions of the same brand in one town are one project (unless their addresses differ)
BRANDS = ["wawa", "sheetz", "mcdonald", "chick fil a", "chickfila", "starbucks", "dunkin", "taco bell", "wendys", "burger king", "popeyes",
          "chipotle", "panera", "dutch bros", "7 brew", "7brew", "seven brew", "raising cane", "checkers", "arbys", "kfc", "five guys",
          "jersey mike", "wingstop", "zaxby", "culvers", "white castle", "qdoba", "crumbl", "scooters coffee", "tim hortons",
          "turkey hill", "royal farms", "rutters", "quickchek", "quick chek", "7 eleven", "walmart", "target store", "aldi", "lidl", "giant food",
          "weis markets", "wegmans", "home depot", "lowes", "costco", "sams club", "bjs wholesale", "tractor supply", "dollar general",
          "family dollar", "dollar tree", "autozone", "advance auto", "cvs", "rite aid", "walgreens", "planet fitness", "amazon",
          "aspen dental", "take 5", "tommys express", "mister car wash", "chase bank", "wells fargo", "td bank", "pnc bank"]


def brand_of(*texts):
    t = re.sub(r"[’‘'`]", "", " ".join(x or "" for x in texts).lower())
    t = " " + re.sub(r"[^a-z0-9]+", " ", t) + " "
    for b in BRANDS:
        if f" {b}" in t:
            return b.replace("chickfila", "chick fil a").replace("7brew", "7 brew").replace("seven brew", "7 brew").replace("quickchek", "quick chek")
    return None


PROJECT_STATUS = ["active", "approved", "denied", "withdrawn", "stalled", "extension requested", "no recent update"]
ZONING_CATS = ("zoning text or map amendment", "zoning text amendment")


def status_of(stage, outcome, category, last_seen, today, direct=True):
    """Where a project stands: a board decision when there is one, otherwise how recently it was heard."""
    o = (outcome or "").lower()
    if stage == "withdrawn" or re.match(r"\s*(application |plan |request )?withdrawn", o):
        return "withdrawn"
    if stage == "decision denied" or re.match(r"\s*(denied|disapproved|rejected)", o):
        return "denied"
    if stage == "opened":                 # from news: the business opened / the building is finished
        return "completed"
    if stage == "under construction":     # from news: shovels in the ground
        return "under construction"
    if stage in ("plan approved", "decision granted", "recorded", "state permit issued", "zoning permit issued") or \
            (stage in ("final plan", "ordinance/rezoning") and re.match(r"\s*(approved|adopted|enacted|granted)", o)):
        return "approved"
    from datetime import date
    try:
        quiet = (today - date.fromisoformat(str(last_seen)[:10])).days
    except Exception:
        quiet = 0
    if quiet > 365:
        if category in ZONING_CATS or stage == "ordinance/rezoning":
            return "no recent update"      # ordinances don't 'die' the way projects do
        # 'stalled' needs the town's own records: a county review is a one-time look, so silence there means nothing
        return "stalled" if direct else "no recent update"
    if stage == "extension/time request":
        return "extension requested"
    return "active"


class UF:
    def __init__(s): s.p = {}
    def find(s, x):
        s.p.setdefault(x, x)
        while s.p[x] != x:
            s.p[x] = s.p[s.p[x]]; x = s.p[x]
        return x
    def union(s, a, b): s.p[s.find(a)] = s.find(b)


MAINTENANCE = r"\broof\b|repaint|painting|\bquote\b|\bbids?\b|repairs?\b|lawn|snow removal|boiler|hvac|gutter|board[- ]?up|clean[- ]?out"


def categorize(cats, texts, names=()):
    # upkeep of authority-owned buildings (roof quotes, repaint bids): judged on the name only
    if any(re.search(MAINTENANCE, n or "", re.I) for n in names) and not any(c and c != "other" for c in cats):
        return "property maintenance"
    good = [CATEGORY_FIX.get(c, c) for c in cats if c and c != "other"]
    if good:
        top = Counter(good).most_common()
        # prefer a specific category over 'residential minor' if both appear
        return top[0][0]
    blob = " ".join(t for t in texts if t)
    for rx, cat in CATEGORY_RULES:
        if re.search(rx, blob, re.I):
            return cat
    return "other"


from datetime import date as _date
TODAY = _date.today()


def build(rows):
    """rows: dicts with id, municipality_key, meeting_date, plan_number, name, address, parcel, ... Returns (pipeline, mapping)."""
    uf = UF()
    owners = defaultdict(list)  # key -> row ids
    # a plan number shared by different addresses in one document is a batch approval (e.g. one resolution
    # approving five certificates), not a project id: don't link on it
    doc_plan_addrs = defaultdict(set)
    for r in rows:
        for k in plan_keys(r.get("plan_number")):
            doc_plan_addrs[(r["document_id"], k)].add(frozenset(addr_keys(r.get("address"), r.get("name"))))
    batch_keys = {(d, k) for (d, k), a in doc_plan_addrs.items() if len(a) > 1}
    for r in rows:
        m = r["municipality_key"]
        keys = {("plan", k) for k in plan_keys(r.get("plan_number")) if (r["document_id"], k) not in batch_keys}
        keys |= {("parcel", k) for k in parcel_keys(r.get("parcel"))}
        keys |= {("addr", k) for k in addr_keys(r.get("address"), r.get("name"))}
        nk = name_key(r.get("name"))
        r["_brand"] = brand_of(r.get("name"), r.get("applicant"))
        # A news story about a chain (Sheetz, Wawa...) joins a project only by address: a town can have several of
        # the same chain, and a story with no address must never borrow another store's location.
        chain_news = str(r["id"]).startswith("news:") and r["_brand"]
        if chain_news:
            r["_brand"] = None
        elif nk and (r.get("category") or "") not in ("zoning text or map amendment", "zoning text amendment") or (nk and r.get("plan_number")):
            keys.add(("name", nk))
        same = SAME.get((m, re.sub(r"[^a-z0-9]+", " ", (r.get("name") or "").lower()).strip()))
        if same:
            keys.add(("same", str(same[0])))
            r["_same"] = same
        r["_keys"] = keys
        uf.find(r["id"])
        for k in keys:
            owners[(m,) + k].append(r["id"])
    # same brand in the same town: one project, unless the mentions name more than one address
    by_brand = defaultdict(list)
    for r in rows:
        if r["_brand"] and (r.get("category") or "") not in ("zoning text or map amendment", "zoning text amendment"):
            by_brand[(r["municipality_key"], r["_brand"])].append(r)
    for (m, b), rs in by_brand.items():
        addrs = {frozenset(addr_keys(r.get("address"), r.get("name"))) for r in rs} - {frozenset()}
        if len(rs) > 1 and len(addrs) <= 1:
            owners[(m, "brand", b)] = [r["id"] for r in rs]
    for ids in owners.values():
        for i in ids[1:]:
            uf.union(ids[0], i)

    groups = defaultdict(list)
    for r in rows:
        groups[uf.find(r["id"])].append(r)

    pipeline, mapping, used_ids = [], {}, set()
    for g in groups.values():
        for r in g:   # a date far in the future is a misread file name, never a real meeting
            if r.get("meeting_date") and str(r["meeting_date"]) > FUTURE_CAP:
                r["meeting_date"] = None
        g.sort(key=lambda r: (str(r.get("meeting_date") or ""), str(r["id"])))
        m = g[0]["municipality_key"]
        anchor = sorted(f"{k[0]}:{k[1]}" for r in g for k in r["_keys"]) or [f"row:{g[0]['document_id']}:{g[0]['name']}"]
        # two groups can share their first key (same brand in one town, different addresses): use the next key that's free
        for a in anchor + ["|".join(anchor) + "|" + str(g[0]["id"])]:
            pid = hashlib.md5(f"{m}|{a}".encode()).hexdigest()[:16]
            if pid not in used_ids:
                break
        used_ids.add(pid)

        def latest(field):
            for r in reversed(g):
                if r.get(field) not in (None, ""):
                    return r[field]
            return None

        def common(field):
            vals = [r[field] for r in g if r.get(field)]
            return Counter(vals).most_common(1)[0][0] if vals else None

        stages = [r.get("stage") for r in g if r.get("stage") and r.get("stage") != "other"]
        meaningful = [r for r in g if r.get("stage") and r.get("stage") != "other"]
        cur_stage = (meaningful[-1]["stage"] if meaningful else (g[-1].get("stage") or "other"))
        timeline = [dict(date=r.get("meeting_date"), board=r.get("board"), kind=r.get("kind"), stage=r.get("stage"),
                         outcome=r.get("outcome"), request=r.get("request"), document_id=r.get("document_id"),
                         url=r.get("url"), source_page=r.get("source_page"))
                    for r in g]
        rec = dict(
            id=pid, municipality_key=m, municipality=g[0].get("municipality"),
            name=common("name"), address=common("address") or latest("address"), parcel=latest("parcel"),
            plan_numbers=sorted({r["plan_number"] for r in g if r.get("plan_number")}),
            owner=latest("owner"), applicant=latest("applicant"), zoning=latest("zoning"), use=latest("use"),
            size=latest("size"), acres=latest("acres"), square_feet=latest("square_feet"),
            category=categorize([r.get("category") for r in g], [r.get("name") for r in g] + [r.get("use") for r in g] + [r.get("request") for r in g],
                                [r.get("name") for r in g]),
            stage=cur_stage, outcome=latest("outcome"), request=latest("request"),
            status=status_of(cur_stage, latest("outcome"), None, g[-1].get("meeting_date"), TODAY,
                             direct=any(str(r.get("document_id") or "").split("/")[0].removesuffix("-plans") == m for r in g)),
            boards=sorted({r["board"] for r in g if r.get("board")}),
            first_seen=g[0].get("meeting_date"), last_seen=g[-1].get("meeting_date"), mentions=len(g),
            timeline=timeline)
        same = next((r["_same"] for r in g if r.get("_same")), None)
        if same:
            rec["name"] = same[1] or rec["name"]
            rec["address"] = same[2] or rec["address"]
        if rec["status"] == "stalled" and rec["category"] in ZONING_CATS:
            rec["status"] = "no recent update"
        pipeline.append(rec)
        for r in g:
            mapping[r["id"]] = pid
    return pipeline, mapping


SQL_SETUP = """
create table if not exists pipeline (
  id text primary key, municipality_key text references municipalities(key), municipality text,
  name text, address text, parcel text, plan_numbers text[], owner text, applicant text, zoning text, use text, size text,
  acres numeric, square_feet numeric, category text, stage text, outcome text, request text, boards text[],
  first_seen date, last_seen date, mentions int, timeline jsonb, updated_at timestamptz default now());
alter table pipeline enable row level security;
alter table projects add column if not exists pipeline_id text;
alter table pipeline add column if not exists news jsonb;
alter table pipeline add column if not exists news_first date;
alter table pipeline add column if not exists status text;
alter table pipeline add column if not exists county text;
create index if not exists pipeline_muni on pipeline (municipality_key, last_seen desc);
create index if not exists pipeline_cat on pipeline (category, last_seen desc);
"""


def attach_news(conn, rows, pipeline, mapping):
    """Attach news linked by exact address (tools/news_link.py) to each project. Strict: the article's matched address
    must be the same house number + street as one of the project's own addresses, in the same municipality."""
    import addr as A
    if not conn.execute("select to_regclass('public.project_news')").fetchone()[0]:
        return
    news = conn.execute("""select municipality_key, matched_address, url, outlet, headline, published::text, summary, facts
                           from project_news where verified >= 2 order by published nulls last""").fetchall()
    by_muni = defaultdict(list)
    for n in news:
        parsed = A.parse(n[1].split(",")[0], need_suffix=False)
        if parsed:
            by_muni[n[0]].append((parsed[0], n))
    own = defaultdict(set)  # pipeline id -> its addresses
    for r in rows:
        for a in A.parse(r.get("address") or ""):
            own[mapping[r["id"]]].add(a)
    linked = 0
    for p in pipeline:
        items, seen = [], set()
        for a in own.get(p["id"], ()):
            for na, n in by_muni.get(p["municipality_key"], ()):
                if A.same(a, na) and n[2] not in seen:
                    seen.add(n[2])
                    items.append(dict(matched_address=n[1], url=n[2], outlet=n[3], headline=n[4], date=n[5],
                                      summary=n[6], facts=n[7] or {}))
        items.sort(key=lambda x: x["date"] or "9999")
        p["news"] = items
        p["news_first"] = next((x["date"] for x in items if x["date"]), None)
        linked += bool(items)
    print(f"news: {len(news)} linked articles attached to {linked} projects")


DEP_REPORT_URL = "http://cedatareporting.pa.gov/Reportserver/Pages/ReportViewer.aspx?/Public/DEP/CW/SSRS/"
DEP_PAGE = "https://www.pa.gov/agencies/dep/programs-and-services/water/clean-water/wastewater-management/npdes-and-wqm-public-notice.html"
ADDRESS_NAME = re.compile(r"^\d+[a-z]?\s+[\w .'-]+?\b(rd|road|st|street|ave|avenue|pike|hwy|highway|ln|lane|dr|drive|blvd|boulevard|way|ct|court|pl|place|tpke|turnpike)\b\.?", re.I)


TRACKED_COUNTIES = {"lehigh", "northampton", "berks"}   # counties with a full municipality registry
ABBR = [(r"\btwp\b\.?", "township"), (r"\bboro\b\.?", "borough"), (r"\bmt\.?\s", "mount "), (r"\bft\.?\s", "fort "),
        (r"^e\.?\s", "east "), (r"^w\.?\s", "west "), (r"^n\.?\s", "north "), (r"^s\.?\s", "south "), (r"\bupr\.?\s", "upper "),
        (r"\blwr\.?\s", "lower ")]


def statewide_key(text, county):
    """Key and display name for a town outside the registries, from text like 'Caln Township, Chester County',
    'E. Whiteland Twp' or 'Coatesville City': town without its type + county ('caln-chester'). Same key whichever
    source names it, so DEP permits and county reviews of one project meet. Returns (key, name) or (None, None)."""
    t = re.split(r",|\(|\s-\s", text or "")[0].strip()
    t = re.sub(r"\b(county|co\.)\b.*$", "", t, flags=re.I).strip() if re.search(r"\bcounty\b", t, re.I) and len(t.split()) > 2 else t
    low = t.lower()
    for rx, rp in ABBR:
        low = re.sub(rx, rp, low)
    kind = (re.search(r"\b(township|borough|city|town)\b", low) or [None])[0]
    base = re.sub(r"^(city|borough|township|town) of\s+", "", low)
    base = re.sub(r"\s+(township|borough|city|town)$", "", base).strip()
    if not base or len(base) < 3 or re.search(r"various|multiple|county|countywide|n/a|unknown", base):
        return None, None
    slug = lambda x: re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")
    name = base.title() + (f" {kind.title()}" if kind and kind != "city" else "")
    if kind == "city":
        name = f"City of {base.title()}"
    if kind == "city" and slug(base) == slug(county):   # York City vs York Township
        return f"{slug(base)}-city-{slug(county)}", name
    return f"{slug(base)}-{slug(county)}", name


NEWS_STAGE = {}   # news stages pass through as-is ("opened" -> completed, "under construction")


def add_news_mentions(conn, rows, resolve):
    """Projects found by reading development news stories (tools/news_projects.py). Each joins a project already tracked
    when its address or name matches in the same town, otherwise it starts one marked as coming from the news."""
    try:
        news = conn.execute("""select id, article_id, outlet, title, url, published::text, name, address, municipality, county,
                                      developer, use, category, stage, acres, square_feet, units, summary from news_mentions""").fetchall()
    except Exception:
        conn.rollback(); return {}
    extra, n = {}, 0
    for (nid, aid, outlet, title, url, pub, name, addr, muni, county, dev, use, cat, stage, acres, sqft, units, summary) in news:
        cty = re.sub(r"\s*county$", "", county or "", flags=re.I).strip()
        if not muni or not name:
            continue
        if cty and cty.lower() not in PA_COUNTIES:
            # Not a Pennsylvania county: an out-of-state story (Harrisburg, NC; New Castle County, DE) is left out.
            # The one fix: a PA town given as the county ('Lower Nazareth', county 'Nazareth') -> that town's county.
            place = resolve(cty)
            if not place or re.sub(r"[^a-z]", "", cty.lower()) == re.sub(r"[^a-z]", "", muni.lower()) or (place.get("county") or "").lower() not in PA_COUNTIES:
                continue
            cty = place["county"]
        m = resolve(muni, (cty.lower(),)) if cty else resolve(muni)
        if m:
            key, mname = m["key"], m["name"]
        else:
            key, mname = statewide_key(muni, cty)
            if not key:
                continue
            extra[key] = {"name": mname, "county": cty}
        size = ", ".join(x for x in [f"{int(units)} units" if units else "", f"{acres:g} acres" if acres else "",
                                     f"{int(sqft):,} sq ft" if sqft else ""] if x) or None
        rows.append(dict(id=f"news:{nid}", document_id=f"news:{aid}", municipality_key=key, municipality=mname, board=f"News: {outlet}",
                         meeting_date=pub, plan_number=None, name=name, address=addr, parcel=None, owner=None, applicant=dev,
                         request=summary or title, zoning=None, size=size, acres=acres, square_feet=sqft, use=use,
                         category=cat, stage=NEWS_STAGE.get(stage, stage), outcome=None, kind="news", url=url, source_page=url,
                         project_municipality=muni))
        n += 1
    print(f"news stories added as mentions: {n} ({len(extra)} towns outside the tracked regions)")
    return extra


def add_dep_filings(conn, rows, resolve):
    """Statewide DEP construction stormwater filings (tools/dep_permits.py) as project mentions: each joins a project already
    found in reviews/agendas when its permit number, name or address matches, otherwise it starts one. Towns outside the
    registries get a key built from town + county. Returns {key: {name, county}} for those towns."""
    try:
        deps = conn.execute("""select id, permit_no, report, permit_type, application_type, disposition, facility, applicant, county,
                                      municipality, received::text, comment_end::text, final_action::text from dep_filings""").fetchall()
    except Exception:
        conn.rollback(); return {}
    slug = lambda t: re.sub(r"[^a-z0-9]+", "-", (t or "").lower()).strip("-")
    extra = {}
    for (fid, permit, report, ptype, atype, disp, facility, applicant, county, muni, received, comment_end, final) in deps:
        cty = re.sub(r"\s*county$", "", county or "", flags=re.I).strip()
        if not muni:
            continue
        m = resolve(muni, (cty.lower(),)) if cty else None
        if m:
            key, mname = m["key"], m["name"]
        else:
            key, mname = statewide_key(muni, cty)
            if not key:
                continue
            extra[key] = {"name": mname, "county": cty}
        name = re.sub(r"^PA[DI]\d{6}\s*", "", facility or "", flags=re.I).strip() or f"Construction site ({applicant})"
        addr = ADDRESS_NAME.match(name)
        applied = report == "application"
        when = received if applied else final
        req = f"{ptype} ({(atype or '').lower()})" + (f"; public comment until {comment_end}" if comment_end else "")
        rows.append(dict(id=f"dep:{fid}", document_id=f"dep:{permit}", municipality_key=key, municipality=mname, board="PA DEP",
                         meeting_date=when, plan_number=permit, name=name, address=addr.group(0) if addr else None, parcel=None,
                         owner=None, applicant=applicant, request=req, zoning=None, size=None, acres=None, square_feet=None, use=None,
                         category=None, stage="state permit applied" if applied else f"state permit {(disp or 'issued').lower()}",
                         outcome=None if applied else disp, kind="permit",
                         url=DEP_REPORT_URL + ("WMS_Applications_NOIS" if applied else "WMS_Final_NPDES_WQM_Actions"),
                         source_page=DEP_PAGE, project_municipality=muni))
    print(f"DEP filings added as mentions: {len(deps)} ({len(extra)} towns outside the tracked regions)")
    return extra


PHL_MINOR = re.compile(r"single[- ]family|two[- ]family|household living \((?:one|two|single|1|2)|\brow ?(?:home|house)|accessory|roof ?deck|\bdeck\b|"
                       r"\bfence\b|\bgarage\b|\bcurb ?cut\b|home occupation|family day ?care|\bsign(?:s|age)?\b", re.I)


def add_phl_zoning(conn, rows, resolve):
    """Philadelphia ZBA cases and zoning permits (tools/phl_zoning.py) as project mentions. A ZBA case carries the number
    of the permit it's about, so the case and the permit land on one project."""
    try:
        recs = conn.execute("""select id, source, number, related_permit, address, parcel, opa_account, owner, applicant, kind,
                                      description, event_date::text, status, decision, commercial, raw from phl_zoning""").fetchall()
    except Exception:
        conn.rollback(); return 0
    from urllib.parse import quote
    m = resolve("City of Philadelphia", ("philadelphia",))
    key, mname = (m["key"], m["name"]) if m else ("philadelphia-city-philadelphia", "City of Philadelphia")
    n = 0
    for (rid, src, number, related, addr, parcel, opa, owner, applicant, kind, desc, when, status, decision, commercial, raw) in recs:
        if not addr or not when:
            continue
        desc = re.sub(r"\s+", " ", desc or "").strip()
        res = " ".join(str((raw or {}).get(k) or "") for k in ("decision", "meetingresult", "appealstatus")).lower()
        hearing_note = ""
        if src == "zba" and when > str(TODAY):   # hearing still ahead: date the case by when it was filed
            filed = str((raw or {}).get("createddate") or "")[:10]
            hearing_note = f" (hearing scheduled {when})"
            when = filed if filed and filed <= str(TODAY) else str(TODAY)
        if src == "zba":
            if re.search(r"withdrawn", res):
                stage, outcome = "withdrawn", "withdrawn"
            elif re.search(r"refused|denied|city affirmed", res):
                stage, outcome = "decision denied", "denied"
            elif re.search(r"granted|approved", res):
                stage, outcome = "decision granted", "granted"
            elif re.search(r"continu", res):
                stage, outcome = "hearing continued", None
            else:
                stage, outcome = "hearing scheduled", None
            board, plan = "Philadelphia Zoning Board of Adjustment", related or number
            url = "https://www.phila.gov/departments/zoning-board-of-adjustment/"
        else:
            stage, outcome = "zoning permit issued", status
            board, plan = "Philadelphia L&I (zoning permit)", number
            url = "https://www.phila.gov/departments/department-of-licenses-and-inspections/"
        cat = "residential minor" if PHL_MINOR.search(desc) and not re.search(r"\b([3-9]|\d{2,})\s*(?:dwelling )?units\b|multi-?family|mixed[- ]use", desc, re.I) else None
        rows.append(dict(id=f"phl:{rid}", document_id=f"phl:{rid}", municipality_key=key, municipality=mname, board=board,
                         meeting_date=when, plan_number=plan, name=addr_title(addr), address=addr_title(addr), parcel=opa or parcel,
                         owner=owner, applicant=applicant, request=((f"{kind}: {desc}" if kind else desc)[:880] + hearing_note), zoning=None,
                         size=None, acres=None, square_feet=None, use=None, category=cat, stage=stage, outcome=outcome,
                         kind="permit" if src == "permit" else "hearing", url=f"https://atlas.phila.gov/{quote(addr)}/zoning",
                         source_page=url, project_municipality="Philadelphia"))
        n += 1
    print(f"Philadelphia zoning cases and permits added as mentions: {n}")
    return n


def add_pgh_permits(conn, rows, resolve):
    """Pittsburgh development permits (tools/pgh_permits.py) as project mentions; they join a project already found in
    the City's or county's records when the permit number, name or address matches."""
    try:
        recs = conn.execute("""select id, permit_type, work_type, description, owner, contractor, commercial, value::float,
                                      issue_date::text, parcel, address, neighborhood, status from pgh_permits""").fetchall()
    except Exception:
        conn.rollback(); return 0
    from urllib.parse import quote
    m = resolve("City of Pittsburgh", ("allegheny",))
    key, mname = (m["key"], m["name"]) if m else ("pittsburgh-allegheny", "City of Pittsburgh")
    n = 0
    for (pid, ptype, wtype, desc, owner, contractor, comm, value, when, parcel, addr, hood, status) in recs:
        if not addr or not when:
            continue
        desc = re.sub(r"\s+", " ", desc or "").strip()
        early = ptype in ("Plan Review Meeting", "Land Operations Permit")
        stage = "sketch/concept" if ptype == "Plan Review Meeting" else "zoning permit issued"
        cat = "residential minor" if (comm or "").lower().startswith("resid") and PHL_MINOR.search(desc) and \
            not re.search(r"\b([3-9]|\d{2,})\s*(?:dwelling )?units\b|multi-?family|townho", desc, re.I) else None
        req = f"{ptype}" + (f" ({wtype})" if wtype else "") + (f": {desc}" if desc else "") + \
              (f" — project value ${value:,.0f}" if value else "") + (f" — {hood}" if hood else "")
        rows.append(dict(id=f"pgh:{pid}", document_id=f"pgh:{pid}", municipality_key=key, municipality=mname,
                         board="Pittsburgh PLI (permit)" if not early else f"Pittsburgh PLI ({ptype.lower()})",
                         meeting_date=when, plan_number=pid, name=addr_title(addr), address=addr_title(addr), parcel=parcel,
                         owner=owner if owner not in (None, "None") else None,
                         applicant=contractor if contractor not in (None, "None") else None, request=req[:900], zoning=None,
                         size=None, acres=None, square_feet=None, use=None, category=cat, stage=stage, outcome=None if early else status,
                         kind="permit", url=f"https://pittsburghpa.gov/pli/", source_page="https://data.wprdc.org/dataset/pli-permits",
                         project_municipality="Pittsburgh"))
        n += 1
    print(f"Pittsburgh permits added as mentions: {n}")
    return n


def main():
    sys.path.insert(0, os.path.dirname(__file__))
    from db import connect, run_ddl
    from psycopg.rows import dict_row
    from psycopg.types.json import Jsonb
    conn = connect()
    run_ddl(conn, SQL_SETUP + "\nalter table projects add column if not exists project_municipality text;")
    rows = conn.cursor(row_factory=dict_row).execute("""
        select p.id, p.document_id, p.municipality_key, p.board, p.meeting_date::text as meeting_date, p.plan_number, p.name,
               p.address, p.parcel, p.owner, p.applicant, p.request, p.zoning, p.size, p.acres::float as acres,
               p.square_feet::float as square_feet, p.use, p.category, p.stage, p.outcome, d.kind, d.municipality,
               d.url, d.source_page, p.project_municipality
        from projects p join documents d on d.id = p.document_id""").fetchall()
    resolve, reg = muni_resolver()
    regional = {r["municipality_key"] for r in rows if r["municipality_key"] in REGIONAL_COUNTIES}
    extra_munis = {}
    for r in rows:  # file projects from regional documents (LVPC, BCPC, counties) under the town they are in
        if r["municipality_key"] in regional:
            cties = REGIONAL_COUNTIES[r["municipality_key"]]
            m = resolve(r.get("project_municipality"), cties)
            if m:
                r["municipality_key"], r["municipality"] = m["key"], m["name"]
            elif len(cties) == 1 and cties[0] not in TRACKED_COUNTIES:   # a county outside the registries
                key, name = statewide_key(r.get("project_municipality"), cties[0])
                if key:
                    r["municipality_key"], r["municipality"] = key, name
                    extra_munis[key] = {"name": name, "county": cties[0].title()}
    extra_munis.update(add_dep_filings(conn, rows, resolve))
    add_phl_zoning(conn, rows, resolve)
    add_pgh_permits(conn, rows, resolve)
    extra_munis.update(add_news_mentions(conn, rows, resolve))
    pipeline, mapping = build(rows)
    if os.environ.get("LINK_DRY"):   # test mode: compare with what is saved now, change nothing
        before = conn.execute("select count(*) from pipeline").fetchone()[0]
        print(f"DRY RUN: {before} projects saved now -> {len(pipeline)} after this change")
        print("DRY status:", Counter(p["status"] for p in pipeline).most_common())
        for b in ("raising cane", "mcdonald", "wawa", "chick fil a", "7 brew"):
            for p in pipeline:
                if p["name"] and brand_of(p["name"]) == b:
                    print(f"DRY  {b}: {p['municipality']} | {p['name'][:60]} | {p['mentions']}x | {p['status']}")
        for p in [p for p in pipeline if p["status"] in ("denied", "withdrawn")][:10]:
            print(f"DRY dead: {p['municipality']} | {(p['name'] or '')[:55]} | {p['status']} | {p['last_seen']}")
        for p in [p for p in pipeline if p["status"] == "stalled" and p["category"] not in ("residential minor",)][:10]:
            print(f"DRY stalled: {p['municipality']} | {(p['name'] or '')[:55]} | {p['stage']} | {p['last_seen']}")
        return
    attach_news(conn, rows, pipeline, mapping)
    with conn.transaction():
        for k in {p["municipality_key"] for p in pipeline} - {x[0] for x in conn.execute("select key from municipalities").fetchall()}:
            m = reg.get(k) or extra_munis.get(k) or {"name": k, "county": None}
            conn.execute("insert into municipalities (key, name, county) values (%s,%s,%s) on conflict do nothing",
                         (k, m["name"], m.get("county")))
        county_of = {k: ((reg.get(k) or extra_munis.get(k) or {}).get("county") or "").title() or None
                     for k in {p["municipality_key"] for p in pipeline}}
        conn.execute("delete from pipeline")
        with conn.cursor() as cur:
            cur.executemany("""insert into pipeline (id, municipality_key, municipality, name, address, parcel, plan_numbers, owner, applicant,
                    zoning, use, size, acres, square_feet, category, stage, outcome, request, boards, first_seen, last_seen, mentions, timeline, news, news_first, status, county)
                    values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                [(p["id"], p["municipality_key"], p["municipality"], p["name"], p["address"], p["parcel"], p["plan_numbers"],
                  p["owner"], p["applicant"], p["zoning"], p["use"], p["size"], p["acres"], p["square_feet"], p["category"],
                  p["stage"], p["outcome"], p["request"], p["boards"], p["first_seen"], p["last_seen"], p["mentions"],
                  Jsonb(p["timeline"]), Jsonb(p.get("news") or []), p.get("news_first"), p["status"],
                  county_of.get(p["municipality_key"])) for p in pipeline])
            cur.executemany("update projects set pipeline_id = %s where id = %s",
                            [(v, k) for k, v in mapping.items() if not str(k).startswith(("dep:", "news:", "phl:", "pgh:"))])
    run_ddl(conn, open(os.path.join(os.path.dirname(__file__), "..", "db", "access.sql")).read())
    conn.commit(); conn.autocommit = True   # clear out the rows the rebuild replaced, so reads stay fast
    try:
        conn.execute("vacuum (analyze) pipeline")
    except Exception as ex:
        print("  vacuum skipped:", str(ex)[:80])
    conn.autocommit = False
    print("access rules applied (public teaser + members-only pipeline); members on list:",
          conn.execute("select count(*) from members").fetchone()[0])
    report(rows, pipeline)


def report(rows, pipeline):
    print(f"{len(rows)} mentions -> {len(pipeline)} projects")
    print("categories:", Counter(p["category"] for p in pipeline).most_common())
    print("stages:", Counter(p["stage"] for p in pipeline).most_common())
    multi = sorted((p for p in pipeline if p["mentions"] > 1), key=lambda p: -p["mentions"])
    print(f"{len(multi)} projects appear in more than one document")
    for p in multi[:15]:
        print(f"  {p['mentions']:>2}x {p['municipality_key']}: {p['name']} | {p['address']} | {p['category']} | {p['stage']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:  # local test: python link_projects.py export.jsonl
        rows = [json.loads(l) for l in open(sys.argv[1])]
        pipeline, _ = build(rows)
        report(rows, pipeline)
        if len(sys.argv) > 2:
            json.dump(pipeline, open(sys.argv[2], "w"), default=str, indent=0)
    else:
        main()
