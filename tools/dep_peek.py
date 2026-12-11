import requests
for u in ["https://zoningtrack.com/signup", "https://zoningtrack.com/login"]:
    t = requests.get(u, timeout=30).text
    print("LIVE", u, "password-signup" if "auth.signUp(" in t else "-", "sender-named" if "hello@zoningtrack.com" in t else "-", "supabase-wording" if "from Supabase" in t else "")
