"""Run with PYTHONPATH pointing to the patched M650 source and its tests directory."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import runpy
from tempfile import TemporaryDirectory
from time import monotonic
import unittest

from fleet_desk.collector import Service
from test_desk import publish, record


class IncrementalRetention(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        sources = []
        for sid in ('A', 'B'):
            (self.root / sid).mkdir()
            sources.append(dict(source_id=sid, export_root=str(self.root / sid), account_key='account-'+sid,
                                deployment_id='fleet-'+sid, environment='DEMO'))
        self.path = self.root / 'data' / 'history.sqlite'
        self.config = dict(database=str(self.path), sources=sources, max_database_bytes=2 * 1024**3,
                           retention=dict(days=7, managed_root=str(self.root), logs_directory=str(self.root/'logs'),
                                          export_roots=[source['export_root'] for source in sources]))
        self.old = (datetime.now(timezone.utc)-timedelta(days=8)).strftime('%Y-%m-%d %H:%M:%S')
        self.service = Service(self.config)
        self.addCleanup(lambda: self.service.close())

    def publish_pair(self, sequence):
        for sid in ('A', 'B'):
            publish(self.root / sid, str(sequence), [record(sid, sequence, 'account_snapshot', dict(equity='100'))])

    def footprint(self):
        return sum(p.stat().st_size for p in self.path.parent.glob('history.sqlite*'))

    def test_vps_size_archive(self):
        db = self.service.collector.db
        # Seed ~one production archive, including full payload storage and time/identity indexes.
        current = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        for start in range(0, 116000, 500):
            with db:
                times = [self.old if n < 16000 else current for n in range(start, start+500)]
                db.executemany("""INSERT INTO originals(scope,record_id,fact,first_record,type,observed,accepted_at)
                    VALUES('archive',?,zeroblob(900),?,'incident_event',?,?)""",
                    ((str(n), b'{"padding":"' + b'x'*900 + b'"}', t, t) for n,t in enumerate(times,start)))
                db.executemany("INSERT INTO deliveries VALUES('archive','session','events',?,?,zeroblob(1100))",
                               ((n,str(n)) for n in range(start,start+500)))
                db.executemany("INSERT INTO delivery_receipts VALUES('archive','session','events',?,?)",
                               ((n,t.replace(' ','T')+'Z') for n,t in enumerate(times,start)))
        for start in range(0, 13000, 100):
            with db:
                db.executemany("""INSERT INTO segments(source,segment_hash,header,raw,accepted_at)
                    VALUES('archive',?,x'00',zeroblob(32000),?)""",
                    ((str(n),self.old if n < 1800 else current) for n in range(start,start+100)))
        with db:
            db.executemany("""INSERT INTO office_export_files VALUES('A',?,?,?,0,0,0,0,?)""",
                           ((str(n),f'old-{n}.ready.json',f'old-{n}.ndjson',self.old if n < 1800 else current)
                            for n in range(13000)))
        for index in ('office_receipts_age', 'office_export_age', 'office_segments_age', 'office_quarantine_age'):
            db.execute('DROP INDEX '+index)
        self.service.close()
        begin = monotonic()
        self.service = Service(self.config)
        startup = monotonic() - begin
        db = self.service.collector.db
        maximum = self.footprint()
        self.assertGreater(maximum, 800 * 1024**2)
        latency = []
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=ro', uri=True)) as reader:
            reader.execute('BEGIN')
            before = reader.execute('SELECT MAX(id) FROM originals').fetchone()
            for seq in range(1, 1100):
                self.publish_pair(seq)
                begin = monotonic()
                results = self.service.poll()
                latency.append(monotonic()-begin)
                self.assertEqual([r['status'] for r in results], ['IMPORTED']*2)
                maximum = max(maximum,self.footprint())
                self.assertFalse(db.in_transaction)
                # Producer rotates accepted exports. Keep the fixture spool bounded.
                for sid in ('A','B'):
                    for suffix in ('.ready.json','.ndjson'):
                        (self.root/sid/(str(seq)+suffix)).unlink()
                if seq == 4:
                    self.assertEqual(before,reader.execute('SELECT MAX(id) FROM originals').fetchone())
                    reader.rollback()
                if self.service.cleanup_batches is None:
                    break
        self.assertIsNone(self.service.cleanup_batches)
        self.assertGreater(seq,1)
        self.assertLess(max(latency),5)
        self.assertLess(maximum + 24 * 1024**2,self.config['max_database_bytes'])
        self.assertEqual(db.execute("SELECT value FROM office_retention_state WHERE key='cursor_floor'").fetchone(), ('16000',))
        for table in ('originals','deliveries','delivery_receipts'):
            self.assertEqual(db.execute('SELECT COUNT(*) FROM '+table).fetchone(), (116000-16000+2*seq,))
        self.assertEqual(db.execute('SELECT count(*) FROM segments').fetchone(),(13000-1800+2*seq,))
        print(f'archive_peak_MiB={maximum/1024**2:.1f} migration_s={startup:.3f} polls={seq} max_poll_s={max(latency):.3f}')

    def test_restart_and_lock_between_retention_batches(self):
        db = self.service.collector.db
        with db:
            db.executemany("INSERT INTO segments VALUES('A',?,x'00',x'00',?)",
                           ((str(n),self.old) for n in range(7)))
        self.service.poll()
        self.assertIsNotNone(self.service.cleanup_batches)
        self.service.close()
        self.service = Service(self.config)
        self.service.poll()
        db = self.service.collector.db
        db.execute('PRAGMA busy_timeout=0')
        # No sources on this one poll, so the real lock reaches the maintenance transaction.
        sources = self.config['sources']
        self.config['sources'] = []
        with closing(sqlite3.connect(self.path)) as blocker:
            blocker.execute('BEGIN IMMEDIATE')
            with self.assertRaises(sqlite3.OperationalError) as raised:
                self.service.poll()
            self.assertEqual(raised.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
        self.config['sources'] = sources
        self.publish_pair(1)
        self.assertEqual([r['status'] for r in self.service.poll()], ['IMPORTED']*2)
        self.service.poll()
        self.assertEqual(db.execute('SELECT COUNT(*) FROM segments WHERE accepted_at=?',(self.old,)).fetchone(),(0,))
        self.assertGreater(self.service.next_cleanup, monotonic())

    def test_full_legacy_archive_recovers_without_raising_its_budget(self):
        self.service.close()
        with closing(sqlite3.connect(self.path)) as legacy:
            legacy.execute('PRAGMA auto_vacuum=NONE')
            legacy.execute('VACUUM')
            with legacy:
                legacy.executemany("INSERT INTO segments VALUES('A',?,x'00',zeroblob(65536),?)",
                                   ((str(n),self.old) for n in range(400)))
            self.assertEqual(legacy.execute('PRAGMA auto_vacuum').fetchone(),(0,))
        with self.assertRaisesRegex(RuntimeError, 'offline incremental-vacuum migration'):
            Service(self.config)
        migrate = runpy.run_path(str(Path(__file__).with_name('prepare-retention-archive.py')))['prepare']
        backup = self.path.with_suffix('.backup')
        migrate(self.path, backup)
        with closing(sqlite3.connect(backup.as_uri()+'?mode=ro',uri=True)) as saved:
            self.assertEqual(saved.execute('PRAGMA auto_vacuum').fetchone(), (0,))
            self.assertEqual(saved.execute('SELECT count(*) FROM segments').fetchone(), (400,))
        self.service = Service(self.config)
        db = self.service.collector.db
        # Stand in for the remaining headroom at the 2 GiB physical admission threshold.
        budget = self.footprint() + 23*1024**2
        self.config['max_database_bytes'] = budget
        self.publish_pair(1)
        seen = []
        for i in range(800):
            seen.extend(r['source_id'] for r in self.service.poll())
            self.assertLessEqual(self.footprint(), budget)
            if sorted(seen) == ['A','B']:
                break
        self.assertGreater(i,0)
        self.assertEqual(sorted(seen),['A','B'])
        self.assertEqual(db.execute('SELECT DISTINCT status FROM office_source_state').fetchall(),[('AVAILABLE',)])
        self.assertEqual(self.config['max_database_bytes'],budget)

    def test_restarted_polls_advance_past_permanently_skipped_export_files(self):
        db = self.service.collector.db
        with db:
            db.executemany("INSERT INTO office_export_files VALUES('missing',?,?,?,0,0,0,0,?)",
                           ((str(n),'file','data',self.old) for n in range(20)))
            db.executemany("INSERT INTO originals(scope,record_id,fact,first_record,type,observed,accepted_at) "
                           "VALUES('archive',?,x'00',x'00','incident_event','stamp',?)",
                           ((str(n),self.old) for n in range(200)))
        for count in (72,0):
            self.service.close()
            self.service = Service(self.config)
            self.service.poll()
            db = self.service.collector.db
            self.assertEqual(db.execute('SELECT count(*) FROM originals').fetchone(),(count,))
        self.assertEqual(db.execute("SELECT value FROM office_retention_state WHERE key='cursor_floor'").fetchone(),('200',))
        self.assertIsNone(db.execute("SELECT value FROM office_retention_state WHERE key='export_after'").fetchone())

    def test_actual_budget_gate_keeps_pending_file_and_resumes(self):
        self.publish_pair(1)
        self.config['max_database_bytes'] = self.footprint() + 24*1024**2 - 1
        self.assertFalse(self.service.poll())
        db = self.service.collector.db
        self.assertEqual(db.execute("SELECT status FROM office_source_state").fetchall(), [('BUFFER_LIMIT',)]*2)
        self.assertTrue((self.root/'B/1.ready.json').is_file())
        self.config['max_database_bytes'] = 2*1024**3
        self.assertEqual([r['status'] for r in self.service.poll()], ['IMPORTED']*2)


if __name__ == '__main__':
    unittest.main()
