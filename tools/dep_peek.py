"""Probe (read-only): how far ahead of the news ZoningTrack saw projects."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect(); q=lambda s: c.execute(s).fetchall()
base = """from pipeline where news_first is not null and first_seen is not null and first_seen <= current_date
          and news_first <= current_date and first_seen >= current_date - 730"""
print("T n", q(f"select count(*), count(*) filter (where first_seen < news_first), count(*) filter (where first_seen = news_first), count(*) filter (where first_seen > news_first) {base}"))
print("T lead_days", q(f"""select percentile_cont(0.5) within group (order by news_first - first_seen),
     round(avg(news_first - first_seen)), percentile_cont(0.75) within group (order by news_first - first_seen)
     {base} and first_seen < news_first"""))
print("T lead_all_median", q(f"select percentile_cont(0.5) within group (order by news_first - first_seen) {base}"))
print("T by_cat", q(f"""select category, count(*), percentile_cont(0.5) within group (order by news_first - first_seen)
     {base} and first_seen < news_first group by 1 having count(*) >= 5 order by 2 desc limit 10"""))
print("T buckets", q(f"""select case when news_first-first_seen>=365 then '12mo+' when news_first-first_seen>=180 then '6-12mo'
     when news_first-first_seen>=90 then '3-6mo' when news_first-first_seen>=30 then '1-3mo' else 'under 1mo' end b, count(*)
     {base} and first_seen < news_first group by 1 order by 2 desc"""))
print("T examples", q(f"""select name, municipality, category, first_seen, news_first, news_first-first_seen
     {base} and first_seen < news_first and category in ('industrial/warehouse','retail','restaurant','mixed-use','data center','office','medical','hotel/hospitality','multifamily')
     and name !~* '^\\d' order by (news_first-first_seen) desc limit 15"""))
