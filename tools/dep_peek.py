"""Probe: NY / VA state GIS reachability."""
import requests
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
for u in ["https://gisservices.its.ny.gov/arcgis/rest/services/NYS_Tax_Parcels_Public/MapServer?f=json",
          "https://gisservices.its.ny.gov/arcgis/rest/services?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Parcels/FeatureServer?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services?f=json"]:
    try:
        r = requests.get(u, headers=H, timeout=30); print("GIS", r.status_code, u, r.text[:200].replace("\n", " "))
    except Exception as e: print("GIS ERR", u, str(e)[:160])
