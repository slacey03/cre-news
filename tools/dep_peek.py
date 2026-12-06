import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("FLAG", c.execute("select data->>'title', real_link from news_articles where data->>'title' ilike '%%Flagship car wash%%'").fetchall())
print("LEFT", c.execute("select count(*) filter (where real_link is null), count(*) from news_articles").fetchone())
