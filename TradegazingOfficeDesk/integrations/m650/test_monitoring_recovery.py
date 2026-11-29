from contextlib import closing, redirect_stderr
from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from fleet_desk import __main__ as cli, projection
from fleet_desk import retention
from fleet_desk.collector import Service
from fleet_desk.vendor.telemetry import encode_records, segment_header


class MonitoringRecovery(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.database = root / 'history.sqlite'
        exports = root / 'exports'
        exports.mkdir()
        self.config = dict(database=str(self.database), fresh_seconds=600, max_database_bytes=128 * 1024**2, sources=[
            dict(source_id='nova', export_root=str(exports), account_key='demo',
                 environment='DEMO', deployment_id='test', terminal_id='terminal')])
        self.service = Service(self.config)
        self.addCleanup(self.service.close)

    def hold_write_lock(self):
        db = sqlite3.connect(self.database)
        self.addCleanup(db.close)
        db.execute('BEGIN IMMEDIATE')
        self.service.collector.db.execute('PRAGMA busy_timeout=0')
        return db

    def run_main(self, command, stop):
        with patch.object(cli.sys, 'argv', ['fleet_desk', '--config', 'fixture.json', command]), \
             patch.object(cli, 'load', return_value=self.config), \
             patch.object(cli, 'install_log'), \
             patch.object(cli, 'Service', return_value=self.service), \
             patch.object(cli.threading, 'Event', return_value=stop), \
             patch.object(cli.threading, 'Thread'):
            cli.main()

    def test_continuous_collector_recovers_from_real_sqlite_lock(self):
        db = self.hold_write_lock()
        stop = Mock()

        def wait(_seconds):
            if stop.wait.call_count == 1:
                db.rollback()
                return
            raise KeyboardInterrupt

        stop.wait.side_effect = wait
        output = StringIO()
        with redirect_stderr(output):
            self.run_main('collect', stop)
        self.assertIn('SQLITE_BUSY', output.getvalue())
        self.assertEqual(stop.wait.call_count, 2)
        self.assertEqual(db.execute('SELECT source,status FROM office_source_state').fetchall(),
                         [('nova', 'AVAILABLE')])

    def test_collect_once_surfaces_the_same_lock(self):
        self.hold_write_lock()
        with self.assertRaises(sqlite3.OperationalError) as exc:
            self.run_main('collect-once', Mock())
        self.assertEqual(exc.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)

    def test_continuous_collector_surfaces_non_lock_sqlite_error(self):
        self.service.collector.db.execute('DROP TABLE office_source_state')
        with self.assertRaises(sqlite3.OperationalError) as exc:
            self.run_main('collect', Mock())
        self.assertEqual(exc.exception.sqlite_errorcode, sqlite3.SQLITE_ERROR)

    def test_lock_after_segment_commit_is_retried_without_duplicate_or_lost_acknowledgement(self):
        exports = Path(self.config['sources'][0]['export_root'])
        stamp = '2026-11-29T00:00:00Z'
        records = [dict(schema_version='fleet-monitoring/1.2', record_type='account_snapshot',
                        record_id='account-1', source_id='nova', session_id='session', stream_id='events',
                        sequence='1', account_key='demo', environment='DEMO', deployment_id='test',
                        observed_at_utc=stamp, published_at_utc=stamp, quality={}, payload=dict(equity='102'))]
        filename = 'first.ndjson'
        (exports / filename).write_bytes(encode_records(records))
        (exports / 'first.ready.json').write_text(json.dumps(segment_header(records, filename)))
        db = self.service.collector.db
        db.execute('PRAGMA busy_timeout=0')
        remember = retention.remember_export

        def lock_acknowledgement(*args):
            with closing(sqlite3.connect(self.database)) as blocker:
                blocker.execute('BEGIN IMMEDIATE')
                return remember(*args)

        with patch.object(retention, 'remember_export', side_effect=lock_acknowledgement):
            with self.assertRaises(sqlite3.OperationalError) as exc:
                self.service.poll()
        self.assertEqual(exc.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM originals').fetchone(), (1,))
        self.assertEqual(db.execute('SELECT status FROM office_source_state').fetchall(), [])
        self.assertEqual(db.execute('SELECT COUNT(*) FROM office_imports').fetchone(), (0,))
        self.assertEqual(db.execute('SELECT COUNT(*) FROM office_export_files').fetchone(), (0,))

        result, = self.service.poll()
        self.assertEqual((result['status'], result['imported']), ('IMPORTED', 0))
        self.assertEqual(db.execute('SELECT COUNT(*) FROM originals').fetchone(), (1,))
        self.assertEqual(db.execute('SELECT COUNT(*) FROM office_export_files').fetchone(), (1,))
        self.assertEqual(db.execute('SELECT status FROM office_imports').fetchall(), [('IMPORTED',)])
        self.assertEqual(db.execute('SELECT status FROM office_source_state').fetchall(), [('AVAILABLE',)])

    def test_current_on_existing_archive_preserves_evidence_and_uses_indexes(self):
        now = datetime(2026, 11, 29, tzinfo=timezone.utc)
        scope = '["demo","DEMO",null]'
        indexes = ('office_originals_scope_observed', 'office_originals_scope_type_observed',
                   'office_originals_current_session')
        db = self.service.collector.db
        for name in indexes:
            db.execute('DROP INDEX ' + name)

        def original(record, kind, at, session, payload, supersedes=None):
            raw = json.dumps(dict(
                record_id=record, record_type=kind, observed_at_utc=at, source_id='nova',
                account_key='demo', environment='DEMO', deployment_id='test', session_id=session,
                supersedes_record_id=supersedes, quality={}, payload=payload)).encode()
            return scope, record, raw, raw, kind, at

        active = '2026-11-28T23:59:55Z'
        older = '2026-11-28T20:00:00Z'
        fixtures = [
            original('account', 'account_snapshot', active, 'active', dict(equity='102', positions=0)),
            original('mode', 'capability_manifest', older, 'active', dict(position_mode='HEDGING')),
            original('pool', 'pool_snapshot', older, 'active', dict(pool='p', risk='1')),
            original('replacement', 'pool_snapshot', active, 'active', dict(pool='p', risk='2'), 'pool'),
            original('variant', 'variant_snapshot', older, 'active', dict(pool='p', revision='v1')),
            original('heartbeat', 'telemetry_health', older, 'active', dict(source_state='RUNNING')),
        ]
        fixtures.extend(original(f'old-{i}', 'variant_snapshot', older, 'inactive',
                                 dict(pool='p', revision='ignored')) for i in range(10000))
        with db:
            db.executemany('INSERT INTO originals(scope,record_id,fact,first_record,type,observed) '
                           'VALUES(?,?,?,?,?,?)', fixtures)
        statements = []
        connect = sqlite3.connect

        def traced_connect(*args, **kwargs):
            reader_db = connect(*args, **kwargs)
            reader_db.set_trace_callback(statements.append)
            return reader_db

        expected = projection.desk(self.config, now=now, current_only=True)
        upgraded = Service(self.config)
        self.addCleanup(upgraded.close)
        with patch.object(sqlite3, 'connect', traced_connect):
            actual = projection.desk(self.config, now=now, current_only=True)
        self.assertEqual(actual, expected)
        account, = actual['accounts']
        self.assertEqual(account['position_mode'], 'HEDGING')
        self.assertEqual([p['payload']['risk'] for p in account['pools']], ['2'])
        self.assertEqual([v['payload']['revision'] for v in account['variants']], ['v1'])
        self.assertEqual(account['source_state'], 'RUNNING')
        with closing(connect(self.database.as_uri() + '?mode=ro', uri=True)) as reader_db:
            plans = '\n'.join(line[-1] for sql in statements if 'FROM originals' in sql
                              for line in reader_db.execute('EXPLAIN QUERY PLAN ' + sql))
        for name in indexes:
            self.assertIn(name, plans)


if __name__ == '__main__':
    unittest.main()
