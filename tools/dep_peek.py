"""Check: the saved-copy function refuses the public key; a real document has text."""
import os, requests, psycopg
K = "sb_publishable_BwmJpTu23Omlk5F8ZfXW7A__UnnnEyX"; U = "https://jrlircehkzivwkcauzdt.supabase.co"
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    did, n = c.execute("select id, length(body) from documents where body is not null order by loaded_at desc limit 1").fetchone()
print("SAMPLE doc has", n, "characters stored")
r = requests.post(f"{U}/rest/v1/rpc/document_text", json={"doc_id": did}, headers={"apikey": K, "Content-Type": "application/json"}, timeout=30)
print("ANON", r.status_code, r.text[:160])
