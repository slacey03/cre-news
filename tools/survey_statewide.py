"""Statewide source survey for Pennsylvania (one-off, run on GitHub).

Part A - statewide sources: for each URL, is it allowed by robots.txt for our collector, what comes back (status, type,
size, title), and for DEP's report server whether a CSV export works.
Part B - all 67 county planning agencies: official county website (from the county's Wikipedia entry), the planning
pages linked from it, and how many recent (2025-2026) plan-review / agenda / report files those pages link to.
Writes registry/out/pa_sources.json and registry/out/pa_counties.csv (uploaded as a workflow artifact).
"""
import csv, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from urllib import robotparser
from urllib.parse import urljoin, urlparse, quote

import requests
from bs4 import BeautifulSoup

UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
OUT = os.path.join(os.path.dirname(__file__), "..", "registry", "out")
S = requests.Session(); S.headers["User-Agent"] = UA

COUNTIES = """Adams Allegheny Armstrong Beaver Bedford Berks Blair Bradford Bucks Butler Cambria Cameron Carbon Centre Chester
Clarion Clearfield Clinton Columbia Crawford Cumberland Dauphin Delaware Elk Erie Fayette Forest Franklin Fulton Greene
Huntingdon Indiana Jefferson Juniata Lackawanna Lancaster Lawrence Lebanon Lehigh Luzerne Lycoming McKean Mercer Mifflin
Monroe Montgomery Montour Northampton Northumberland Perry Philadelphia Pike Potter Schuylkill Snyder Somerset Sullivan
Susquehanna Tioga Union Venango Warren Washington Wayne Westmoreland Wyoming York""".split()

SSRS = "http://cedatareporting.pa.gov/Reportserver/Pages/ReportViewer.aspx?/Public/DEP/CW/SSRS/"
STATEWIDE = [
    ("DEP apps/NOIs without comment (incl. general NPDES NOIs)", SSRS + "WMS_APP_NOI_NO_COM_PRD"),
    ("DEP apps with comment periods", SSRS + "WMS_Applications_NOIS"),
    ("DEP final actions", SSRS + "WMS_Final_NPDES_WQM_Actions"),
    ("PA public notices (PNA)", "https://www.publicnoticepa.com/"),
    ("PA Bulletin", "https://www.pacodeandbulletin.gov/"),
    ("DEP eFACTS", "https://www.ahs.dep.pa.gov/eFACTSWeb/"),
    ("PennDOT HOP (EPS)", "https://www.epermitting.penndot.pa.gov/"),
]
PLANNING = re.compile(r"planning|land development|subdivision|community development|development review", re.I)
REVIEWISH = re.compile(r"review|subdivision|land.?dev|sld|agenda|minutes|report|action|plans? received|monthly", re.I)
DOC = re.compile(r"\.(pdf|docx?|xlsx?)(\?|$)|/DocumentCenter/View/|/ViewFile/|download", re.I)
ROBOTS = {}


def allowed(url):
    host = urlparse(url).scheme + "://" + urlparse(url).netloc
    if host not in ROBOTS:
        rp = robotparser.RobotFileParser()
        try:
            r = S.get(host + "/robots.txt", timeout=30)
            if r.status_code in (401, 403):
                rp.parse(["User-agent: *", "Disallow: /"])
            elif r.status_code >= 400 or "html" in r.headers.get("content-type", "").lower():
                rp.parse([])
            else:
                rp.parse(r.text.splitlines())
            ai = bool(re.search(r"user-agent:\s*(gptbot|claudebot|ccbot|anthropic)", r.text or "", re.I)) if r.ok else False
        except Exception:
            rp.parse([]); ai = None
        ROBOTS[host] = (rp, ai)
    rp, ai = ROBOTS[host]
    return rp.can_fetch(UA, url), ai


def get(url, **kw):
    ok, _ = allowed(url)
    if not ok:
        raise PermissionError("robots.txt disallows")
    time.sleep(2)
    return S.get(url, timeout=45, **kw)


def title_of(html):
    m = re.search(r"<title[^>]*>(.*?)</title>", html or "", re.I | re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip()[:90] if m else ""


def part_a():
    out = []
    for name, url in STATEWIDE:
        rec = {"name": name, "url": url}
        try:
            ok, ai = allowed(url); rec.update(robots_ok=ok, blocks_ai_bots=ai)
            r = get(url); rec.update(status=r.status_code, type=r.headers.get("content-type", "")[:40], bytes=len(r.content),
                                    title=title_of(r.text))
            if "cedatareporting" in url:   # SSRS: try a direct CSV export through the report server's URL access
                exp = url.replace("/Pages/ReportViewer.aspx?", "?") + "&rs:Format=CSV"
                e = get(exp); rec.update(csv_status=e.status_code, csv_type=e.headers.get("content-type", "")[:40],
                                         csv_bytes=len(e.content), csv_head=e.text[:600])
            else:
                soup = BeautifulSoup(r.text, "html.parser")
                rec["links_sample"] = [(a.get_text(" ", strip=True)[:50], urljoin(url, a["href"])[:120])
                                       for a in soup.find_all("a", href=True)][:40]
                rec["forms"] = [(f.get("action"), [i.get("name") for i in f.find_all(["input", "select"])][:12])
                                for f in soup.find_all("form")][:5]
        except Exception as e:
            rec["error"] = str(e)[:200]
        print("A", json.dumps({k: v for k, v in rec.items() if k not in ("links_sample", "forms", "csv_head")}))
        out.append(rec)
    return out


def county_site(county):
    """Official website from the county's Wikipedia infobox."""
    name = "Philadelphia" if county == "Philadelphia" else f"{county}_County,_Pennsylvania"
    r = S.get("https://en.wikipedia.org/wiki/" + quote(name), timeout=30)
    soup = BeautifulSoup(r.text, "html.parser")
    for row in soup.select("table.infobox tr"):
        th = row.find("th")
        if th and "website" in th.get_text(" ", strip=True).lower():
            a = row.find("a", href=True)
            if a and a["href"].startswith("http"):
                return a["href"]
    a = soup.select_one("span.official-website a[href^=http]")
    return a["href"] if a else None


def part_b_one(county):
    rec = {"county": county}
    try:
        site = county_site(county); rec["website"] = site
        if not site:
            return rec
        ok, ai = allowed(site); rec.update(robots_ok=ok, blocks_ai_bots=ai)
        if not ok:
            return rec
        home = get(site); rec["home_status"] = home.status_code
        soup = BeautifulSoup(home.text, "html.parser")
        cands = []
        for a in soup.find_all("a", href=True):
            t = a.get_text(" ", strip=True); u = urljoin(site, a["href"])
            if PLANNING.search(t) or PLANNING.search(urlparse(u).path):
                cands.append(u.split("#")[0])
        cands = list(dict.fromkeys(cands))[:6]
        pages, best = [], None
        seen = set()
        queue = [(u, 0) for u in cands]
        while queue and len(seen) < 14:
            u, depth = queue.pop(0)
            if u in seen:
                continue
            seen.add(u)
            try:
                if not allowed(u)[0]:
                    continue
                r = get(u)
            except Exception:
                continue
            if "html" not in r.headers.get("content-type", ""):
                continue
            s2 = BeautifulSoup(r.text, "html.parser")
            docs = []
            for a in s2.find_all("a", href=True):
                t = a.get_text(" ", strip=True); h = urljoin(u, a["href"])
                if DOC.search(h) and REVIEWISH.search(t + " " + h):
                    docs.append((t[:60], h[:140]))
                elif depth < 1 and (PLANNING.search(t) or REVIEWISH.search(t)) and urlparse(h).netloc == urlparse(u).netloc:
                    queue.append((h.split("#")[0], depth + 1))
            recent = [d for d in docs if re.search(r"202[56]", d[0] + d[1])]
            pages.append({"url": u, "title": title_of(r.text), "review_docs": len(docs), "recent": len(recent),
                          "sample": recent[:5] or docs[:3]})
            if not best or len(recent) > best["recent"]:
                best = pages[-1]
        rec.update(planning_pages=len(pages), best_page=best and best["url"], best_recent=best and best["recent"],
                   best_sample=best and best["sample"], pages=pages)
    except Exception as e:
        rec["error"] = str(e)[:200]
    print("B", json.dumps({k: rec.get(k) for k in ("county", "website", "robots_ok", "blocks_ai_bots", "planning_pages",
                                                     "best_page", "best_recent", "error")}))
    return rec


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    a = part_a()
    with ThreadPoolExecutor(8) as ex:
        b = list(ex.map(part_b_one, COUNTIES))
    json.dump({"statewide": a, "counties": b}, open(os.path.join(OUT, "pa_sources.json"), "w"), indent=1)
    with open(os.path.join(OUT, "pa_counties.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["county", "website", "robots_ok", "blocks_ai_bots", "planning_pages", "best_page",
                                       "best_recent", "sample", "error"])
        for r in b:
            w.writerow([r["county"], r.get("website"), r.get("robots_ok"), r.get("blocks_ai_bots"), r.get("planning_pages"),
                        r.get("best_page"), r.get("best_recent"), json.dumps(r.get("best_sample"))[:400], r.get("error")])
    print("DONE", len(b), "counties")
