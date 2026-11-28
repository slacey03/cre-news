"""Ask DEP's report server (SOAP GetItemParameters) for the valid values of the Chapter 102 report parameters, then
export the first quarter we can, statewide."""
import csv, io, re, requests, html
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA
SOAP = "http://cedatareporting.pa.gov/ReportServer/ReportService2010.asmx"
ROOT = "http://cedatareporting.pa.gov/Reportserver?"
def params(item, values=None):
    vals = "".join(f"<ParameterValue><Name>{n}</Name><Value>{v}</Value></ParameterValue>" for n, v in (values or []))
    body = f'''<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>
<GetItemParameters xmlns="http://schemas.microsoft.com/sqlserver/reporting/2010/03/01/ReportServer"><ItemPath>{item}</ItemPath>
<ForRendering>true</ForRendering><Values>{vals}</Values></GetItemParameters></soap:Body></soap:Envelope>'''
    r = S.post(SOAP, data=body, headers={"Content-Type": "text/xml; charset=utf-8",
               "SOAPAction": "http://schemas.microsoft.com/sqlserver/reporting/2010/03/01/ReportServer/GetItemParameters"}, timeout=60)
    return r
rep = "/Public/DEP/CCD/SSRS/102_Project"
r = params(rep); print("SOAP status", r.status_code, len(r.text)); print(re.sub(r"\s+", " ", r.text)[:300])
if r.ok:
    out = {}
    for p in re.findall(r"<ItemParameter>(.*?)</ItemParameter>", r.text, re.S):
        name = re.search(r"<Name>(.*?)</Name>", p).group(1)
        vv = re.findall(r"<ValidValue><Label>(.*?)</Label><Value>(.*?)</Value></ValidValue>", p)
        out[name] = vv; print("PARAM", name, "multi" if "<MultiValue>true" in p else "", vv[:8], "... total", len(vv))
    regions = [v for _, v in out.get("P_ORG_SEQ_NUM", [])]
    r2 = params(rep, [("P_ORG_SEQ_NUM", x) for x in regions])
    for p in re.findall(r"<ItemParameter>(.*?)</ItemParameter>", r2.text, re.S):
        name = re.search(r"<Name>(.*?)</Name>", p).group(1)
        vv = re.findall(r"<ValidValue><Label>(.*?)</Label><Value>(.*?)</Value></ValidValue>", p)
        out[name] = vv or out.get(name); print("PARAM2", name, vv[:8], "... total", len(vv))
    for p in re.findall(r"<ItemParameter>(.*?)</ItemParameter>", r2.text, re.S):
        if re.search(r"<Name>(P_COUNTY|P_BEGIN_DATE|P_END_DATE)</Name>", p): print("RAW", re.sub(r"\s+", " ", p)[:1500])
    def vv(name):
        for p in re.findall(r"<ItemParameter>(.*?)</ItemParameter>", r2.text, re.S):
            if f"<Name>{name}</Name>" in p:
                return re.findall(r"<ValidValue>(?:<Label>(.*?)</Label>)?\s*<Value>(.*?)</Value>\s*</ValidValue>", p)
        return []
    out["P_COUNTY"], out["P_BEGIN_DATE"], out["P_END_DATE"] = vv("P_COUNTY"), vv("P_BEGIN_DATE"), vv("P_END_DATE")
    print("COUNTY", out["P_COUNTY"][:6], len(out["P_COUNTY"]), "BEGIN", out["P_BEGIN_DATE"][:3], out["P_BEGIN_DATE"][-3:], "END", out["P_END_DATE"][:3])
    counties = out.get("P_COUNTY") or []
    begins, ends = out.get("P_BEGIN_DATE") or [], out.get("P_END_DATE") or []
    if regions and counties and begins and ends:
        for rp in [rep, "/Public/DEP/CCD/SSRS/Chapter_102_all"]:
            q = "".join(f"&P_ORG_SEQ_NUM={x}" for x in regions) + "".join(f"&P_COUNTY={v}" for _, v in counties) \
                + f"&P_BEGIN_DATE={begins[-1][1]}&P_END_DATE={ends[0][1]}&P_STATE_IND=1"
            e = S.get(ROOT + rp + q + "&rs:Format=CSV", timeout=300); t = e.content.decode("utf-8-sig", "ignore")
            if e.status_code != 200:
                m = re.search(r"<li>(.*?)</li>", t, re.S); print("EXPORT", rp, e.status_code, m and re.sub('<[^>]+>', '', m.group(1))[:200]); continue
            rows = list(csv.reader(io.StringIO(t))); print("EXPORT", rp, "OK", len(rows), "rows", "begin", begins[-1], "end", ends[0])
            for x in rows[:8]: print("   ", x[:22])
