from contextlib import closing
from pathlib import Path
import sqlite3
import time

names = {'office_originals_scope_observed', 'office_originals_scope_type_observed',
         'office_originals_current_session'}
database = Path(r'C:\FleetDesk\data\history.sqlite').as_uri() + '?mode=ro'
deadline = time.monotonic() + 90
with closing(sqlite3.connect(database, uri=True, timeout=1)) as db:
    while time.monotonic() < deadline:
        try:
            found = {row[1] for row in db.execute("PRAGMA index_list('originals')")}
            if names <= found:
                break
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode & 0xff not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
        time.sleep(1)
    else:
        raise SystemExit('Collector did not create the three SQLite indexes within 90 seconds')
