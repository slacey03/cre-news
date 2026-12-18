"""Report ZoningTrack's AI spend: extraction batches recorded in the database (extract_batches.cost), by month.
News linking and BuildLV log their cost per run in the workflow logs; the cost-report workflow adds those."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

conn = connect()
rows = conn.execute("""select to_char(date_trunc('month', coalesce(finished_at, submitted_at)), 'YYYY-MM') m,
                              count(*), coalesce(sum(cost), 0), coalesce(sum(input_tokens), 0), coalesce(sum(output_tokens), 0),
                              min(submitted_at)::date
                       from extract_batches where status in ('ended', 'done', 'DONE', 'completed') or cost is not null
                       group by 1 order by 1""").fetchall()
for m, n, cost, tin, tout, first in rows:
    print(f"EXTRACT {m} batches={n} cost={float(cost):.2f} in={tin} out={tout} first={first}")
conn.execute("set statement_timeout = '5min'")
size = conn.execute("""select pg_size_pretty(pg_database_size(current_database())), pg_database_size(current_database()),
                              pg_size_pretty(pg_total_relation_size('documents'))""").fetchone()
print(f"DATABASE size={size[0]} documents_table={size[2]} (Pro plan: 8 GB included)")
docs = conn.execute("select count(*), count(extracted_at) from documents").fetchone()
print(f"DOCUMENTS total={docs[0]} read={docs[1]}")
# Who's behind it (tools/parties.py): tokens logged per project; standard Sonnet prices
try:
    for m, n, tin, tout in conn.execute("""select to_char(date_trunc('month', checked_at), 'YYYY-MM'), count(*),
                                                  coalesce(sum(in_tok), 0), coalesce(sum(out_tok), 0)
                                             from project_parties where in_tok > 0 group by 1 order by 1""").fetchall():
        print(f"PARTIES {m} projects={n} cost={tin / 1e6 * 2.0 + tout / 1e6 * 10.0:.2f} in={tin} out={tout}")
except Exception as e:
    conn.rollback(); print("PARTIES none yet")
