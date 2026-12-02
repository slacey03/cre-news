"""Read-only: does the public API cap rows at 1,000?"""
import requests
H = {"apikey": "sb_publishable_BwmJpTu23Omlk5F8ZfXW7A__UnnnEyX"}
r = requests.get("https://jrlircehkzivwkcauzdt.supabase.co/rest/v1/pipeline_teaser?select=*&limit=5000", headers=H, timeout=60)
print("TEASER rows returned with limit=5000:", len(r.json()) if r.ok else r.text[:200])
r = requests.get("https://jrlircehkzivwkcauzdt.supabase.co/rest/v1/pipeline_teaser?select=*", headers={**H, "Prefer": "count=exact", "Range": "0-0"}, timeout=60)
print("TEASER total:", r.headers.get("content-range"))
