"""Probe (read-only): NVR / Ryan Homes footprint."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
pat = r"\m(nvr|ryan homes)\M"
w = f"""(p.applicant ~* '{pat}' or p.owner ~* '{pat}' or p.name ~* '{pat}' or p.request ~* '{pat}' or p.use ~* '{pat}'
         or (pp.data->'applicant'->>'name') ~* '{pat}' or (pp.data->'owner'->>'name') ~* '{pat}')"""
base = f"from pipeline p left join project_parties pp on pp.pipeline_id = p.id where p.last_seen >= current_date - 365 and p.last_seen <= current_date and {w}"
print("T total", c.execute(f"select count(*), count(distinct p.county) {base}").fetchone())
print("T by_county", c.execute(f"select p.county, count(*) {base} group by 1 order by 2 desc").fetchall())
print("T westmoreland", c.execute(f"select p.municipality, p.name, p.stage, p.last_seen {base} and p.county ilike '%westmoreland%' order by p.municipality, p.name").fetchall())
