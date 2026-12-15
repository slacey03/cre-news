"""Probe (read-only): NY/VA state GIS reachability."""
import requests
for u in ["https://gisservices.its.ny.gov/arcgis/rest/services/NYS_Tax_Parcels_Public/MapServer?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Parcels/FeatureServer?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services?f=json"]:
    try:
        r = requests.get(u, timeout=40, headers={"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com)"})
        print("G", r.status_code, len(r.text), u, r.text[:200].replace("\n", " "))
    except Exception as e:
        print("G ERR", u, str(e)[:150])
