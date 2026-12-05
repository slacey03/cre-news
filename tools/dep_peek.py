import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
for h in ["8cee59bb01179abc8441dffb72d7dcd8e17730bb0ee83129343cab693eab0cc3", "75a70b0ffc526998adbe6e8f36e242f01b3bfa354d5708431383ea2067dddfc9"]:
    m = c.execute("select note, expires_at from members where email_hash=%s", (h,)).fetchone()
    u = c.execute("select count(*) from auth.users where encode(sha256(convert_to(lower(email),'UTF8')),'hex')=%s", (h,)).fetchone()[0]
    print(h[:10], "member:", m, "signed_in:", u)
