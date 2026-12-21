"""Paying subscribers -> members. Checks every 2 minutes; does nothing until the STRIPE_SECRET_KEY secret exists.

For each Stripe subscription that is active, trialing or past_due, the customer's email gets member access until the
end of the paid period plus a 3-day grace (renewals push it forward; a cancelled plan simply runs out).
Only the sha256 of each email is stored (same as every member); emails are never printed.
Use a restricted Stripe key with read access to Customers and Subscriptions only.
"""
import base64, hashlib, json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))

KEY = os.environ.get("STRIPE_SECRET_KEY", "").strip()
if not KEY:
    print("Stripe not connected yet (no STRIPE_SECRET_KEY): nothing to do"); sys.exit(0)
from db import connect

def stripe(path, **params):
    url = f"https://api.stripe.com/v1/{path}?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={"Authorization": "Basic " + base64.b64encode(f"{KEY}:".encode()).decode()})
    return json.load(urllib.request.urlopen(req, timeout=30))

def subscriptions():
    after = None
    while True:
        p = {"status": "all", "limit": 100, "expand[]": ["data.customer"]}
        if after: p["starting_after"] = after
        page = stripe("subscriptions", **p)
        yield from page["data"]
        if not page.get("has_more"): return
        after = page["data"][-1]["id"]


def sync():
    conn = connect()
    n = 0
    for s in subscriptions():
        if s["status"] not in ("active", "trialing", "past_due"):
            continue
        cust = s.get("customer") or {}
        email = (cust.get("email") or "").strip().lower() if isinstance(cust, dict) else ""
        if not email:
            continue
        item = (s.get("items") or {}).get("data", [{}])[0]
        end = s.get("current_period_end") or item.get("current_period_end")      # newer API versions keep it on the item
        if not end:
            continue
        until = datetime.fromtimestamp(end, timezone.utc) + timedelta(days=3)
        plan = (item.get("price") or {}).get("nickname") or (item.get("price") or {}).get("lookup_key") or "subscription"
        h = hashlib.sha256(email.encode()).hexdigest()
        # Which plan: name the Stripe price (lookup key or nickname) with "news", "zoning" or "bundle"/"firm"
        tag = f"{plan}".lower()
        plan_kind = "news" if "news" in tag and "bundle" not in tag else "zoning" if "zoning" in tag and "bundle" not in tag else "bundle"
        conn.execute("""insert into members (email_hash, note, expires_at, plan) values (%s, %s, %s, %s)
                        on conflict (email_hash) do update set
                          expires_at = case when members.expires_at is null then null              -- permanent access stays permanent
                                            else greatest(members.expires_at, excluded.expires_at) end,
                          note = case when members.note like 'stripe%%' or members.expires_at is not null then excluded.note else members.note end,
                          plan = case when members.expires_at is null then members.plan else excluded.plan end""",
                     (h, f"stripe {plan} {s['id']}", until, plan_kind))
        n += 1
    conn.commit(); conn.close()
    print("Stripe: synced", flush=True)   # run logs are public: no subscriber counts
    return n


# GitHub starts "every 15 minutes" schedules hours apart, which would leave a new subscriber waiting. So once Stripe is
# connected, one run keeps checking every couple of minutes for LOOP_MINUTES; the next scheduled run takes over.
stop = time.time() + 60 * int(os.environ.get("LOOP_MINUTES", "0"))
fails = 0
while True:
    try:
        sync(); fails = 0
    except Exception as ex:   # a short outage shouldn't end the run; a lasting one should show as failed
        fails += 1
        print(f"sync failed ({fails} in a row): {type(ex).__name__}", flush=True)
        if fails >= 5 or time.time() > stop:
            raise SystemExit("Stripe sync keeps failing")
    if time.time() > stop:
        break
    time.sleep(120)
