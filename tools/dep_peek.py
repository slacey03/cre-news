"""Read-only: robots.txt rules for Upper Macungie, Lower Macungie and Palmer's Granicus; what our collector's user agent may fetch."""
import requests, urllib.robotparser as rp
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
for host in ["https://www.uppermac.org", "https://uppermac.org", "https://www.lowermac.org", "https://lowermac.org", "https://palmertwp.granicus.com", "https://www.palmertwp.com"]:
    try:
        r = requests.get(host + "/robots.txt", headers={"User-Agent": UA}, timeout=30)
        p = rp.RobotFileParser(); p.parse(r.text.splitlines())
        home = requests.get(host + "/", headers={"User-Agent": UA}, timeout=30)
        print("ROBOTS", host, r.status_code, "| allowed /:", p.can_fetch(UA, host + "/"), "| home", home.status_code, home.url[:60])
        print("   ", r.text[:400].replace("\n", " ¶ "))
    except Exception as e:
        print("ROBOTS", host, "ERR", str(e)[:120])
