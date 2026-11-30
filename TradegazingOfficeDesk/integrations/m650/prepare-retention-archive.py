"""One-time offline format migration. Stop the Collector before invoking this tool."""
from contextlib import closing
from pathlib import Path
import os
import shutil
import sqlite3
import sys


def prepare(source, backup):
    uri = source.resolve().as_uri()
    with closing(sqlite3.connect(uri+'?mode=rw', uri=True, timeout=30)) as db:
        if db.execute('PRAGMA auto_vacuum').fetchone() == (2,):
            return
        # Allow for a rollback snapshot, the VACUUM scratch DB and SQLite's journal.
        archive_bytes = db.execute('PRAGMA page_count').fetchone()[0] * db.execute('PRAGMA page_size').fetchone()[0]
        if shutil.disk_usage(source.parent).free < 4 * archive_bytes + 64 * 1024**2:
            raise RuntimeError('Insufficient migration workspace')
        # Production backup is in a private directory on the same volume. No existing target is replaced.
        with backup.open('xb'):
            pass
        try:
            with closing(sqlite3.connect(backup)) as dst:
                db.backup(dst, pages=512)
            with backup.open('rb+') as output:
                os.fsync(output.fileno())
        except BaseException:
            backup.unlink(missing_ok=True)
            raise

        # VACUUM commits atomically under SQLite locks, including against the spool housekeeper.
        # Use a rollback journal for the one-time rebuild instead of a database-sized WAL checkpoint.
        if db.execute('PRAGMA journal_mode=DELETE').fetchone()[0] != 'delete':
            raise RuntimeError('Migration requires a rollback journal')
        try:
            db.execute('PRAGMA auto_vacuum=INCREMENTAL')
            db.execute('VACUUM')
            if db.execute('PRAGMA auto_vacuum').fetchone() != (2,):
                raise RuntimeError('Incremental vacuum format required')
        finally:
            if db.execute('PRAGMA journal_mode=WAL').fetchone()[0] != 'wal':
                raise RuntimeError('Restore WAL before starting the Collector')


if __name__ == '__main__':
    source, backup = map(Path, sys.argv[1:])
    prepare(source, backup)
    print('Incremental-vacuum archive ready.')
