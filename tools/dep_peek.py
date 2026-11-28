"""eFACTS check: connect with the operating system's certificate store (verification stays on), read robots.txt,
list the public search pages, and look for an authorization search that can filter by type (PAG-02), county and date."""
import re, ssl, requests, truststore
truststore.inject_into_ssl()
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA
B = "https://www.ahs.dep.pa.gov"
for u in [B + "/robots.txt", B + "/eFACTSWeb/", B + "/eFACTSWeb/default.aspx", B + "/eFACTSWeb/criteria_auth.aspx", B + "/eFACTSWeb/searchAuth.aspx"]:
    try:
        r = S.get(u, timeout=60); print("GET", u, r.status_code, len(r.text), re.sub(r"\s+", " ", re.search(r"<title[^>]*>(.*?)</title>", r.text, re.S|re.I).group(1) if "<title" in r.text.lower() else r.text[:300])[:200])
        if u.endswith("robots.txt"): print(r.text[:800])
        for a, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S|re.I)[:60]:
            t = re.sub(r"<[^>]+>|\s+", " ", t).strip()
            if t: print("   LINK", t[:60], "->", a[:120])
        for sel in re.findall(r'<select[^>]*name="([^"]+)"[^>]*>(.*?)</select>', r.text, re.S|re.I)[:8]:
            opts = re.findall(r'<option[^>]*value="([^"]*)"[^>]*>([^<]*)', sel[1])
            print("   SELECT", sel[0], [(v, x.strip()) for v, x in opts if re.search(r"102|PAG|stormwater|construction|county", x, re.I)][:10], "of", len(opts))
        for i in re.findall(r'<input[^>]*name="([^"]+)"', r.text)[:30]:
            if not i.startswith("__"): print("   INPUT", i)
    except Exception as e:
        print("GET", u, "ERROR", str(e)[:200])
