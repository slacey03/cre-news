"""
"Who's behind it": the companies and firms named in a project's own township documents.

For each pipeline project, reads the parts of its agendas / minutes / packets that mention it (plus the text of its
plan-sheet title blocks) and records: applicant, property owner, applicant's engineer (+ plan preparer), township
engineer (+ review letter date), attorney. Every value must come with a verbatim quote; a value whose quote is not
found in the documents is dropped (shown as "Not named"). Nothing is guessed; no addresses of people are recorded.

Linking ("Other projects by these companies"): exact match on normalized COMPANY names only (case, punctuation and
LLC/LP/Inc spelling ignored). Individuals' names are never used to link.

Run: python tools/parties.py sample                -> 10 sample projects, prints results, writes nothing
     python tools/parties.py run N                 -> check up to N projects that are new or have new documents
     python tools/parties.py link                  -> recompute "other projects" links
"""
import hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

MODELS = ["claude-sonnet-5-5", "claude-sonnet-5"]
PRICE_IN, PRICE_OUT = 2.0, 10.0      # USD per million tokens, standard (batch = half)
VERSION = 1
SKIP_CATS = ("residential minor", "zoning text or map amendment", "property maintenance", "historic review")
WIN_BEFORE, WIN_AFTER, PER_DOC, TOTAL = 1500, 2500, 5000, 20000

SETUP = """
create table if not exists project_parties (pipeline_id text primary key, data jsonb, related jsonb default '[]',
  checked_at timestamptz default now(), docs_hash text, version int, model text, in_tok int, out_tok int);
alter table project_parties enable row level security;
create table if not exists parties_batches (id text primary key, model text, status text, items jsonb,
  submitted_at timestamptz default now(), finished_at timestamptz, in_tok bigint, out_tok bigint, cost numeric);
alter table parties_batches enable row level security;
"""

ROLE = {"type": ["object", "null"], "properties": {
    "name": {"type": ["string", "null"], "description": "Exactly as written in the document"},
    "is_company": {"type": ["boolean", "null"], "description": "true for a business, partnership, trust, institution or government body; false for an individual person"},
    "evidence": {"type": ["string", "null"], "description": "Verbatim quote (<=250 chars) from the text above that names this party in this role"}}}
FIRM = {"type": ["object", "null"], "properties": {
    "firm": {"type": ["string", "null"], "description": "Firm/company name exactly as written"},
    "person": {"type": ["string", "null"], "description": "Individual named with the firm in this role (e.g. plan preparer, reviewing engineer, attorney), only if written; else null"},
    "date": {"type": ["string", "null"], "description": "Township engineer only: date of the review letter if written (YYYY-MM-DD), else null"},
    "evidence": {"type": ["string", "null"], "description": "Verbatim quote (<=250 chars) from the text above supporting this"}}}
TOOL = {"name": "record_parties", "description": "Record who is behind this one project, from the text given.",
        "input_schema": {"type": "object", "properties": {
            "applicant": ROLE, "owner": ROLE,
            "applicant_engineer": FIRM, "township_engineer": FIRM, "attorney": FIRM,
            "notes": {"type": ["string", "null"]}}, "required": ["applicant", "owner"]}}
SYSTEM = ("You read excerpts of Pennsylvania municipal meeting documents (agendas, minutes, packets, plan title blocks) "
          "about ONE land-use project and record who is behind it. Rules: use only what the text states about THIS project "
          "(excerpts may also mention other projects - ignore those); never infer or guess; null when not stated. "
          "applicant = applicant/developer/appellant; owner = property owner/landowner/equitable owner as stated. "
          "applicant_engineer = the engineer/surveyor/site designer who prepared the applicant's plans (not the township's). "
          "township_engineer = the municipality's own engineer or reviewing engineer firm (e.g. who wrote the review letter). "
          "attorney = the applicant's attorney or law firm. Never record street addresses, phone numbers or emails of anyone. "
          "An architect, planner, landscape architect or traffic consultant is NOT an engineer: leave those out. "
          "owner only when the text labels them as owner/landowner/record owner/equitable owner or says they own the property. "
          "Put every finding in the fields (notes are only for ambiguity). Each evidence is a SHORT quote (under 150 "
          "characters) copied character-for-character from the excerpts, including the name. Call record_parties exactly once.")

SUFFIX = [(r"\bl\s*\.?\s*l\s*\.?\s*c\b\.?", " llc "), (r"\bl\s*\.?\s*l\s*\.?\s*p\b\.?", " llp "), (r"\bl\s*\.\s*p\b\.?", " lp "),
          (r"\bincorporated\b", " inc "), (r"\binc\b\.?", " inc "), (r"\bcorporation\b", " corp "), (r"\bcorp\b\.?", " corp "),
          (r"\bp\s*\.\s*c\b\.?", " pc "), (r"\bltd\b\.?", " ltd "), (r"&", " and ")]
BIZ = re.compile(r"\b(llc|llp|lp|inc|corp|pc|ltd|co|company|associates|assoc|group|partners|partnership|properties|"
                 r"property|development|developers|realty|holdings|holding|trust|bank|church|engineering|engineers|"
                 r"consulting|consultants|design|land|ventures|investments|enterprises|management|services|"
                 r"authority|district|school|university|college|hospital|health|network|restaurants|stores|usa|"
                 r"america|township|borough|city|county|fund|capital|real estate|builders|homes|construction|"
                 r"law|esquire offices|family|estate)\b", re.I)


def norm(name):
    s = (name or "").lower().replace("’", "'")
    for rx, rep in SUFFIX:
        s = re.sub(rx, rep, s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s.replace("'", ""))
    s = re.sub(r"\bthe\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def flat(s):
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def verified(ev, context, value):
    """Quote must appear in the excerpts (whitespace/case-insensitive), and must contain the value's distinctive words."""
    if not ev or not value:
        return False
    if flat(ev)[:240] not in context:
        # allow quotes trimmed with ... : every piece must be present
        parts = [p for p in re.split(r"\.\.\.|…", flat(ev)) if len(p.strip()) >= 12]
        if not parts or not all(p.strip() in context for p in parts):
            return False
    words = [w for w in re.findall(r"[a-z0-9]+", value.lower()) if len(w) >= 3 and w not in ("llc", "inc", "the", "and", "corp")]
    return all(w in flat(ev) for w in words[:3])


def keys_for(p):
    ks = set()
    addr = p.get("address") or ""
    m = re.search(r"\b(\d{1,6})\s+([A-Za-z][A-Za-z.]+)", addr)
    if m:
        ks.add(f"{m.group(1)} {m.group(2)}".lower())
    pn = p.get("plan_numbers") or []
    pn = pn if isinstance(pn, list) else str(pn).replace(";", ",").split(",")
    if True:
        for x in pn:
            x = str(x)
            if len(x.strip()) >= 4: ks.add(x.strip().lower())
    for f in ("name", "applicant", "owner"):
        for w in re.findall(r"[A-Za-z][A-Za-z'&]{4,}", p.get(f) or ""):
            if w.lower() not in ("township", "borough", "subdivision", "development", "street", "avenue", "road", "plan",
                                 "land", "final", "preliminary", "minor", "major", "proposed", "property", "properties",
                                 "lot", "lots", "addition", "variance", "appeal", "zoning", "commercial", "residential"):
                ks.add(w.lower())
    return [k for k in ks if k]


def context_for(conn, p):
    ids = [t.get("document_id") for t in (p.get("timeline") or []) if isinstance(t, dict)
           and t.get("document_id") and not str(t["document_id"]).startswith("news:")]
    ids = list(dict.fromkeys(ids))
    if not ids:
        return "", [], "", ""
    docs = conn.execute("select id, board, kind, meeting_date, url, body from documents where id = any(%s) and body is not null "
                        "order by meeting_date desc nulls last", (ids,)).fetchall()
    keys = keys_for(p)
    parts, used, total = [], [], 0
    for did, board, kind, date, url, body in docs:
        low = body.lower()
        spans = []
        for k in keys:
            for m in re.finditer(re.escape(k), low):
                spans.append((max(0, m.start() - WIN_BEFORE), min(len(body), m.end() + WIN_AFTER)))
        if not spans and len(body) <= PER_DOC:
            spans = [(0, len(body))]
        spans.sort()
        merged = []
        for a, b in spans:
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        text, n = [], 0
        for a, b in merged:
            if n >= PER_DOC: break
            seg = body[a:min(b, a + PER_DOC - n)]
            text.append(seg); n += len(seg)
        if not text: continue
        chunk = f"\n=== {board} {kind} {date} ===\n" + "\n...\n".join(text)
        if total + len(chunk) > TOTAL: break
        parts.append(chunk); used.append(did); total += len(chunk)
    sheets = conn.execute("""select ps.text from plan_links pl join plan_sheets ps on ps.document_id = pl.document_id and ps.page = pl.page
                              where pl.project_id = %s and ps.text is not null order by pl.score desc nulls last limit 4""",
                          (p["id"],)).fetchall()
    for (t,) in sheets:
        parts.append("\n=== Plan sheet title block ===\n" + t[:1500])
    h = hashlib.sha1(json.dumps(sorted(ids)).encode()).hexdigest()[:16]
    return "".join(parts), used, h, "\n".join(d[5] for d in docs)


def request(model, p, ctx):
    head = (f"Project: {p.get('name')}\nAddress: {p.get('address')}\nMunicipality: {p.get('municipality')} ({p.get('county')} County)\n"
            f"Request: {p.get('request')}\n\n--- EXCERPTS ---\n")
    return dict(model=model, max_tokens=1500, system=SYSTEM, tools=[TOOL], tool_choice={"type": "auto"},
                messages=[{"role": "user", "content": head + ctx}])


def ask(client, model, p, ctx):
    head = (f"Project: {p.get('name')}\nAddress: {p.get('address')}\nMunicipality: {p.get('municipality')} ({p.get('county')} County)\n"
            f"Request: {p.get('request')}\n\n--- EXCERPTS ---\n")
    msg = client.messages.create(model=model, max_tokens=1500, system=SYSTEM, tools=[TOOL],
                                 tool_choice={"type": "auto"},
                                 messages=[{"role": "user", "content": head + ctx}])
    out = next((b.input for b in msg.content if b.type == "tool_use"), {}) or {}
    return out, msg.usage


STREET = re.compile(r"\b\d{1,6}\s+(?:[NSEW]\.?\s+)?[A-Za-z0-9.' ]{2,40}?\b(?:road|rd|street|st|avenue|ave|drive|dr|lane|ln|"
                    r"pike|boulevard|blvd|court|ct|circle|way|place|pl|highway|hwy|terrace|trail|parkway|pkwy)\b\.?[^.;]{0,40}", re.I)


def scrub(ev):
    """Quotes are kept for checking only (never displayed); street addresses and contact details are removed."""
    ev = STREET.sub("[address removed]", ev or "")
    ev = re.sub(r"\S+@\S+|\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}", "[removed]", ev)
    return ev[:250]


def as_obj(x):
    if isinstance(x, str):
        try: x = json.loads(x)
        except ValueError: return {}
    return x if isinstance(x, dict) else {}


def clean(out, ctx):
    c = flat(ctx)
    out = {k: as_obj(v) for k, v in out.items() if k != "notes"}
    res, dropped = {}, []
    for role in ("applicant", "owner"):
        r = out.get(role) or {}
        if role == "owner" and r.get("name") and not re.search(r"own|landowner|titled|property of", r.get("evidence") or "", re.I):
            dropped.append("owner (not labeled owner)"); continue
        if r.get("name") and verified(r.get("evidence"), c, r["name"]):
            nm = re.split(r"\s+c/o\s+|\s+\(c/o", r["name"].strip(), flags=re.I)[0].strip(" ,;")
            res[role] = {"name": nm, "company": bool(r.get("is_company")) and bool(BIZ.search(nm)),
                         "evidence": r.get("evidence")}
        elif r.get("name"):
            dropped.append(role)
    for role in ("applicant_engineer", "township_engineer", "attorney"):
        r = out.get(role) or {}
        firm, person = (r.get("firm") or "").strip(), (r.get("person") or "").strip()
        if not (firm or person): continue
        if not verified(r.get("evidence"), c, firm or person):
            dropped.append(role); continue
        if person and not verified(r.get("evidence"), c, person) and person.lower() not in c:
            person = ""
        ev = (r.get("evidence") or "") + " " + firm
        if role in ("applicant_engineer", "township_engineer") and not re.search(
                r"engineer|engineering|surveyor|surveying|p\.\s?e\.|prepared by|plans? by", ev, re.I):
            dropped.append(role + " (not called an engineer)"); continue
        d = r.get("date") if role == "township_engineer" and r.get("date") and re.match(r"\d{4}-\d{2}-\d{2}$", r["date"]) else None
        res[role] = {"firm": firm or None, "person": person or None, "date": d, "evidence": r.get("evidence")}
    for v in res.values():
        v["evidence"] = scrub(v.get("evidence"))
    return res, dropped


LABEL = {"owner": r"\b(owner|owners|landowner|ownership|owned by|record owner|equitable owner)\b",
         "applicant": r"\b(applicant|appellant|developer|petitioner|on behalf of)\b"}


def fallback(res, p, full):
    """Fill an empty applicant/owner from our earlier extraction, but only if the name is in the documents' full text
    with the role word within 150 characters of it. The quote shown is that passage."""
    text = re.sub(r"\s+", " ", full or "")
    for role in ("owner", "applicant"):
        name = (p.get(role) or "").strip()
        if role in res or not name or len(name) < 4:
            continue
        rx = r"\s*".join(re.escape(w) for w in name.split())
        for m in re.finditer(rx, text, re.I):
            before, after = text[max(0, m.start() - 45): m.start()], text[m.end(): m.end() + 30]
            if re.match(r"\s*[A-Z][a-z]|\s*,?\s*(llc|inc|lp|l\.)", after) and not re.match(r"\s*(LLC|Inc|LP)\b", name.split()[-1]):
                continue   # the match is only the start of a longer name
            near = re.search(LABEL[role] + r"[^.;]{0,25}$", before, re.I) or \
                   re.match(r"\W{0,4}(the |as )?" + LABEL[role], after, re.I)
            if near:
                nm = re.split(r"\s+c/o\s+", name, flags=re.I)[0].strip(" ,;")
                res[role] = {"name": nm, "company": bool(BIZ.search(nm)) and not re.fullmatch(r"[A-Z][a-z]+ [A-Z]\.? ?[A-Z][a-z]+", nm),
                             "evidence": scrub((before + m.group(0) + after).strip()), "from": "earlier extraction, checked against documents"}
                break


def pick_model(client):
    import anthropic
    for m in MODELS:
        try:
            client.models.retrieve(m); return m
        except anthropic.NotFoundError:
            continue
    sys.exit("no model available")


COLS = "id, name, address, municipality, county, category, stage, plan_numbers, applicant, owner, request, timeline, last_seen"


def rows(conn, sql, *a):
    cur = conn.execute(sql, a)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


SAMPLE_SQL = f"""
(select {COLS} from pipeline where municipality ilike 'Lower Nazareth%%' and (address ilike '%%859 Nazareth%%' or name ilike '%%mcdonald%%')
   order by (address ilike '%%859%%') desc, last_seen desc limit 1)
union all
(select {COLS} from (
  select distinct on (category) {COLS} from pipeline p
   where category in ('retail','restaurant','industrial/warehouse','multifamily','residential subdivision','medical',
                      'mixed-use','office','hotel/hospitality','institutional')
     and jsonb_array_length(coalesce(timeline,'[]')) >= 3
     and exists (select 1 from plan_links pl where pl.project_id = p.id)
     and last_seen >= current_date - 365
   order by category, md5(id)) x limit 9)"""


def sample():
    import anthropic
    conn = connect()
    client = anthropic.Anthropic()
    model = pick_model(client)
    tin = tout = 0
    for p in rows(conn, SAMPLE_SQL):
        ctx, used, _, full = context_for(conn, p)
        if not ctx:
            print("T", json.dumps({"project": p["name"], "town": p["municipality"], "error": "no township documents"})); continue
        out, u = ask(client, model, p, ctx)
        res, dropped = clean(out, ctx)
        fallback(res, p, full)
        tin += u.input_tokens; tout += u.output_tokens
        print("T", json.dumps({"id": p["id"], "project": p["name"], "address": p["address"], "town": p["municipality"],
                               "county": p["county"], "category": p["category"], "stage": p["stage"], "docs": len(used),
                               "result": res, "dropped_unverified": dropped, "notes": str(out.get("notes") or "")[:300],
                               "tokens": [u.input_tokens, u.output_tokens]}, default=str, ensure_ascii=False))
    print("T TOTAL", tin, tout, round(tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT, 4), model)
    print("T ELIGIBLE", conn.execute(f"select count(*) from pipeline where coalesce(category,'') not in {SKIP_CATS!r}".replace("[", "(").replace("]", ")")).fetchone(),
          conn.execute(f"select count(*) from pipeline where first_seen >= current_date - 30 and coalesce(category,'') not in {SKIP_CATS!r}").fetchone())


def run(n):
    import anthropic
    from psycopg.types.json import Jsonb
    conn = connect()
    conn.execute(SETUP); conn.commit()
    client = anthropic.Anthropic()
    model = pick_model(client)
    cands = rows(conn, f"""select {COLS} from pipeline p left join project_parties x on x.pipeline_id = p.id
        where coalesce(p.category,'') not in {SKIP_CATS!r} and (x.pipeline_id is null or x.version < {VERSION}
              or x.checked_at < p.last_seen) order by p.last_seen desc limit %s""", n)
    tin = tout = done = 0
    for p in cands:
        ctx, used, h, full = context_for(conn, p)
        old = conn.execute("select docs_hash from project_parties where pipeline_id = %s", (p["id"],)).fetchone()
        if old and old[0] == h:
            conn.execute("update project_parties set checked_at = now() where pipeline_id = %s", (p["id"],)); conn.commit(); continue
        if not ctx:
            res, u = {}, None
        else:
            out, u = ask(client, model, p, ctx)
            res, _ = clean(out, ctx)
            fallback(res, p, full)
            tin += u.input_tokens; tout += u.output_tokens
        conn.execute("""insert into project_parties (pipeline_id, data, docs_hash, version, model, in_tok, out_tok, checked_at)
                        values (%s,%s,%s,%s,%s,%s,%s,now()) on conflict (pipeline_id) do update set data = excluded.data,
                        docs_hash = excluded.docs_hash, version = excluded.version, model = excluded.model,
                        in_tok = excluded.in_tok, out_tok = excluded.out_tok, checked_at = now()""",
                     (p["id"], Jsonb(res), h, VERSION, model, u.input_tokens if u else 0, u.output_tokens if u else 0))
        conn.commit(); done += 1
    print(f"parties: {done} checked, {tin} in / {tout} out, ${tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT:.2f}")
    link(conn)


def link(conn=None):
    """Other projects by the same companies: exact normalized company-name matches; never individuals."""
    from psycopg.types.json import Jsonb
    conn = conn or connect()
    data = conn.execute("""select x.pipeline_id, x.data, p.name, p.municipality, p.stage, p.last_seen
                             from project_parties x join pipeline p on p.id = x.pipeline_id""").fetchall()
    current = {pid: rel for pid, rel in conn.execute("select pipeline_id, related from project_parties").fetchall()}
    changed = 0
    index = {}
    for pid, d, name, town, stage, seen in data:
        d = d or {}
        for role in ("applicant", "owner"):
            r = d.get(role)
            if r and r.get("company") and norm(r["name"]):
                index.setdefault(norm(r["name"]), []).append((pid, role, name, town, stage, str(seen)))
        e = d.get("applicant_engineer")
        if e and e.get("firm") and BIZ.search(e["firm"]):
            index.setdefault("eng:" + norm(e["firm"]), []).append((pid, "engineer", name, town, stage, str(seen)))
    label = {("applicant", "applicant"): "Same applicant", ("owner", "owner"): "Same property owner",
             ("applicant", "owner"): "Applicant here owns that property", ("owner", "applicant"): "Owner here is the applicant there",
             ("engineer", "engineer"): "Same engineering firm"}
    for pid, d, *_ in data:
        d = d or {}
        mine = []
        for role in ("applicant", "owner"):
            r = d.get(role)
            if r and r.get("company") and norm(r["name"]): mine.append((role, norm(r["name"]), r["name"]))
        e = d.get("applicant_engineer")
        if e and e.get("firm") and BIZ.search(e["firm"]): mine.append(("engineer", "eng:" + norm(e["firm"]), e["firm"]))
        rel = {}
        for role, key, shown in mine:
            for opid, orole, oname, otown, ostage, oseen in index.get(key, []):
                if opid == pid or opid in rel: continue
                rel[opid] = {"id": opid, "name": oname, "town": otown, "stage": ostage, "seen": oseen,
                             "by": label[(role, orole)], "company": shown}
        out = sorted(rel.values(), key=lambda r: r["seen"], reverse=True)
        out.sort(key=lambda r: r["by"] == "Same engineering firm")   # company links first, newest first
        if (current.get(pid) or []) != out[:40]:
            conn.execute("update project_parties set related = %s where pipeline_id = %s", (Jsonb(out[:40]), pid)); changed += 1
            if changed % 500 == 0: conn.commit()
    conn.commit()
    print(f"parties: links checked for {len(data)} projects, {changed} changed")


def save(conn, p, res, h, model, tin, tout):
    from psycopg.types.json import Jsonb
    conn.execute("""insert into project_parties (pipeline_id, data, docs_hash, version, model, in_tok, out_tok, checked_at)
                    values (%s,%s,%s,%s,%s,%s,%s,now()) on conflict (pipeline_id) do update set data = excluded.data,
                    docs_hash = excluded.docs_hash, version = excluded.version, model = excluded.model,
                    in_tok = excluded.in_tok, out_tok = excluded.out_tok, checked_at = now()""",
                 (p["id"], Jsonb(res), h, VERSION, model, tin, tout))


def collect(conn, client):
    """Save finished batches. Returns how many are still running."""
    running = 0
    for bid, model, items in conn.execute("select id, model, items from parties_batches where status = 'submitted'").fetchall():
        info = client.messages.batches.retrieve(bid)
        if info.processing_status != "ended":
            running += 1; continue
        tin = tout = n = 0
        for res in client.messages.batches.results(bid):
            pid = items.get(res.custom_id)
            if not pid or res.result.type != "succeeded":
                continue
            msg = res.result.message
            out = next((b.input for b in msg.content if b.type == "tool_use"), {}) or {}
            ps = rows(conn, f"select {COLS} from pipeline where id = %s", pid)
            if not ps: continue
            p = ps[0]
            ctx, _, h, full = context_for(conn, p)     # rebuilt to check every quote against the documents
            r, _ = clean(out, ctx)
            fallback(r, p, full)
            save(conn, p, r, h, model, msg.usage.input_tokens, msg.usage.output_tokens)
            tin += msg.usage.input_tokens; tout += msg.usage.output_tokens; n += 1
            if n % 200 == 0: conn.commit()
        cost = (tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT) / 2
        conn.execute("update parties_batches set status = 'done', finished_at = now(), in_tok = %s, out_tok = %s, cost = %s where id = %s",
                     (tin, tout, cost, bid))
        conn.commit()
        print(f"parties: batch {bid} saved {n} projects, ${cost:.2f}")
    return running


def run_batch(n):
    """Collect finished batches, then submit up to N projects that are new, changed, or never checked (half price)."""
    import anthropic, time
    from psycopg.types.json import Jsonb
    conn = connect()
    conn.execute("set statement_timeout = '15min'")
    conn.execute(SETUP); conn.commit()
    client = anthropic.Anthropic()
    collect(conn, client)
    model = pick_model(client)
    busy = {v for (v,) in conn.execute("select e.value from parties_batches b, jsonb_each_text(b.items) e where b.status = 'submitted'").fetchall()}
    cands = rows(conn, f"""select {COLS} from pipeline p left join project_parties x on x.pipeline_id = p.id
        where coalesce(p.category,'') not in {SKIP_CATS!r} and (x.pipeline_id is null or x.version < {VERSION}
              or x.checked_at < p.last_seen) order by (x.pipeline_id is null) desc, p.last_seen desc limit %s""", n + len(busy))
    items, reqs, same = {}, [], 0
    for p in cands:
        if p["id"] in busy or len(reqs) >= n: continue
        ctx, used, h, full = context_for(conn, p)
        old = conn.execute("select docs_hash from project_parties where pipeline_id = %s", (p["id"],)).fetchone()
        if old and old[0] == h:     # no new documents: nothing to re-read
            conn.execute("update project_parties set checked_at = now() where pipeline_id = %s", (p["id"],)); same += 1; continue
        if not ctx:
            r = {}; fallback(r, p, full); save(conn, p, r, h, model, 0, 0); continue
        cid = f"p{len(reqs)}"
        items[cid] = p["id"]; reqs.append({"custom_id": cid, "params": request(model, p, ctx)})
    conn.commit()
    if reqs:
        batch = client.messages.batches.create(requests=reqs)
        conn.execute("insert into parties_batches (id, model, status, items) values (%s,%s,'submitted',%s)", (batch.id, model, Jsonb(items)))
        conn.commit()
        print(f"parties: submitted batch {batch.id} with {len(reqs)} projects ({same} unchanged skipped)")
    else:
        print(f"parties: nothing new to submit ({same} unchanged)")
    deadline = time.time() + int(os.environ.get("WAIT_MIN", "60")) * 60
    while collect(conn, client) and time.time() < deadline:
        time.sleep(90)
    link(conn)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "sample"
    if mode == "sample": sample()
    elif mode == "run": run(int(sys.argv[2]) if len(sys.argv) > 2 else 200)
    elif mode == "link": link()
    elif mode == "batch": run_batch(int(sys.argv[2]) if len(sys.argv) > 2 else 3000)
