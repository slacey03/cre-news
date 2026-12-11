import requests, json
r = requests.get("https://jrlircehkzivwkcauzdt.supabase.co/auth/v1/settings", headers={"apikey": "sb_publishable_BwmJpTu23Omlk5F8ZfXW7A__UnnnEyX"}, timeout=30)
d = r.json()
print("AUTH", r.status_code, {k: d.get(k) for k in ("mailer_autoconfirm", "disable_signup", "phone_autoconfirm")}, "email" , d.get("external", {}).get("email"))
