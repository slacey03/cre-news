"""eFACTS check: connect with the operating system's certificate store (verification stays on), read robots.txt,
list the public search pages, and look for an authorization search that can filter by type (PAG-02), county and date."""
import re, ssl, socket, subprocess, requests, certifi
# DEP's server sends its certificate without the intermediate. Fetch the intermediate from the issuer URL (AIA) named in
# DEP's own certificate and add it to the normal trusted bundle: verification stays fully on.
pem = ssl.get_server_certificate(("www.ahs.dep.pa.gov", 443))
open("/tmp/leaf.pem", "w").write(pem)
txt = subprocess.run(["openssl", "x509", "-in", "/tmp/leaf.pem", "-noout", "-text"], capture_output=True, text=True).stdout
aia = re.findall(r"CA Issuers - URI:(\S+)", txt); print("AIA", aia, "| issuer:", re.search(r"Issuer: (.*)", txt).group(1)[:120])
der = requests.get(aia[0], timeout=60).content
inter = subprocess.run(["openssl", "x509", "-inform", "DER" if not der.startswith(b"-----") else "PEM", "-outform", "PEM"], input=der, capture_output=True).stdout.decode()
open("/tmp/bundle.pem", "w").write(open(certifi.where()).read() + "\n" + inter)
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA; S.verify = "/tmp/bundle.pem"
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
