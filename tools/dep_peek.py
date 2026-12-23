"""Probe (read-only): permission check for signing out sessions."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
print("T who", c.execute("select current_user").fetchone())
print("T priv", c.execute("select has_table_privilege('auth.sessions','DELETE'), has_table_privilege('auth.sessions','SELECT'), has_table_privilege('auth.refresh_tokens','DELETE')").fetchone())
print("T owners", c.execute("select count(*) from auth.users u join members m on m.email_hash = encode(sha256(convert_to(lower(u.email), 'UTF8')), 'hex') where m.note ilike '%(owner)%'").fetchone())
