"""Probe: retry NY and VA state GIS servers (refused from GitHub on Dec 11). Read-only, metadata only."""
import requests
UA = "ZoningTrack research (+https://zoningtrack.com)"
for u in ["https://gisservices.its.ny.gov/arcgis/rest/services/NYS_Tax_Parcels_Public/MapServer?f=json",
          "https://gisservices.its.ny.gov/arcgis/rest/services?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services?f=json",
          "https://gismaps.vita.virginia.gov/arcgis/rest/services?f=json"]:
    try:
        r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
        j = r.json() if "json" in r.headers.get("content-type", "") else {}
        print("OK", r.status_code, u, "| layers:", [l.get("name") for l in j.get("layers", [])][:6], "| services:", [s.get("name") for s in j.get("services", [])][:12], "| folders:", j.get("folders", [])[:12])
    except Exception as e:
        print("FAIL", u, str(e)[:160])
