"""Find the parameter names DEP's Chapter 102 reports need, then export one quarter statewide as CSV."""
import csv, io, re, collections, requests, html
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA
ROOT = "http://cedatareporting.pa.gov/Reportserver?"
for rep in ["/Public/DEP/CCD/SSRS/102_Project", "/Public/DEP/CCD/SSRS/Chapter_102_all"]:
    e = S.get(ROOT + rep + "&rs:Format=CSV", timeout=120)
    msg = re.sub(r"<[^>]+>", " ", html.unescape(e.text)); print("\n=====", rep, "\n  ERROR:", " ".join(msg.split())[:600])
    v = S.get(ROOT + rep + "&rs:Command=Render", timeout=120).text
    # parameter prompts and their select options
    for sel in re.findall(r'<select[^>]*>(.*?)</select>', v, re.S)[:6]:
        opts = re.findall(r'<option[^>]*value="([^"]*)"[^>]*>([^<]*)</option>', sel)
        print("  SELECT", [(a, html.unescape(b)) for a, b in opts[:12]], "... total", len(opts))
    names = sorted(set(re.findall(r'(?:ParameterName|param)[^"]*"([A-Za-z_]{3,40})"', v)))
    print("  name-ish tokens:", names[:40])
    m = re.findall(r'"ParameterNames?"\s*:\s*\[([^\]]*)\]', v)
    print("  json param names:", m[:3])
