from contextlib import closing
import os
import sqlite3
from unittest import TestCase
from unittest.mock import patch

from core.memory.route_confirmation_schema import (
    DDL, TABLE, ensure_route_confirmation_schema, verify_route_confirmation_schema,
)


class RouteConfirmationSchemaTests(TestCase):
    def test_new_and_existing_repeat_with_either_flag(self):
        for flag in ('0', '1'):
            with self.subTest(flag=flag), patch.dict(os.environ, {'BIORAG_RUTAS_CORRECCION': flag}):
                with closing(sqlite3.connect(':memory:')) as db:
                    ensure_route_confirmation_schema(db)
                    self.assertEqual(db.execute(f'SELECT count(*) FROM {TABLE}').fetchone(), (0,))
                with closing(sqlite3.connect(':memory:')) as db:
                    db.execute('CREATE TABLE existing (content TEXT)')
                    db.execute("INSERT INTO existing VALUES ('synthetic')")
                    db.commit()
                    ensure_route_confirmation_schema(db)
                    before = list(db.iterdump())
                    ensure_route_confirmation_schema(db)
                    self.assertEqual(list(db.iterdump()), before)
                    verify_route_confirmation_schema(db)

    def test_same_columns_without_primary_key_fails_without_mutation(self):
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute(DDL[0].replace(' PRIMARY KEY', ''))
            before = list(db.iterdump())
            with self.assertRaisesRegex(sqlite3.DatabaseError, 'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE'):
                ensure_route_confirmation_schema(db)
            self.assertEqual(list(db.iterdump()), before)
            self.assertFalse(db.in_transaction)

    def test_outer_transaction_is_not_committed(self):
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('BEGIN')
            ensure_route_confirmation_schema(db)
            self.assertTrue(db.in_transaction)
            db.rollback()
            self.assertIsNone(db.execute('SELECT name FROM sqlite_schema WHERE name=?', (TABLE,)).fetchone())

    def test_missing_column_and_changed_check_fail_without_mutation(self):
        for ddl in (
            DDL[0].replace('    created_at REAL NOT NULL,\n', ''),
            DDL[0].replace("'promoted', 'abstained'", "'promoted', 'abstained', 'unexpected'"),
        ):
            with self.subTest(ddl=ddl), closing(sqlite3.connect(':memory:')) as db:
                db.execute(ddl)
                before = list(db.iterdump())
                with self.assertRaisesRegex(sqlite3.DatabaseError, 'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE'):
                    ensure_route_confirmation_schema(db)
                self.assertEqual(list(db.iterdump()), before)
                self.assertFalse(db.in_transaction)

    def test_terminal_state_requires_scrub_in_same_write(self):
        with closing(sqlite3.connect(':memory:')) as db:
            ensure_route_confirmation_schema(db)
            db.execute(f'''INSERT INTO {TABLE}
                (candidate_id, memory_identity, connection_id, episode_id, target,
                 stamp, failed_query, reformulation, context, created_at, expires_at)
                VALUES ('id', 'memory', 'connection', 'episode', 'target', 'stamp',
                        'synthetic query', 'synthetic reformulation', '', 0, 300)''')
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(f"UPDATE {TABLE} SET verdict='descartar'")
            db.execute(f'''UPDATE {TABLE} SET verdict='descartar', failed_query=NULL,
                reformulation=NULL, context=NULL''')
            self.assertEqual(db.execute(f'SELECT verdict, failed_query FROM {TABLE}').fetchone(),
                             ('descartar', None))

    def test_confirmed_expiry_is_distinct_from_abstention_and_scrubs_text(self):
        with closing(sqlite3.connect(':memory:')) as db:
            ensure_route_confirmation_schema(db)
            db.execute(f'''INSERT INTO {TABLE}
                (candidate_id, memory_identity, connection_id, episode_id, target,
                 stamp, failed_query, reformulation, context, created_at, expires_at,
                 verdict, confirmed_at)
                VALUES ('id', 'memory', 'connection', 'episode', 'target', 'stamp',
                        'synthetic query', 'synthetic reformulation', '', 0, 300,
                        'confirmar', 100)''')
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(f"UPDATE {TABLE} SET outcome='expired'")
            db.execute(f'''UPDATE {TABLE} SET outcome='expired', failed_query=NULL,
                reformulation=NULL, context=NULL''')
            self.assertEqual(db.execute(f'''SELECT verdict, outcome, failed_query,
                reformulation, context FROM {TABLE}''').fetchone(),
                ('confirmar', 'expired', None, None, None))
            self.assertEqual(db.execute(f"SELECT count(*) FROM {TABLE} WHERE outcome='abstained'").fetchone(), (0,))
