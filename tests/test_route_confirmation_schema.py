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
            db.execute(DDL[TABLE].replace(' PRIMARY KEY', ''))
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
            DDL[TABLE].replace('    created_at REAL NOT NULL,\n', ''),
            DDL[TABLE].replace("'promoted', 'abstained'", "'promoted', 'abstained', 'unexpected'"),
        ):
            with self.subTest(ddl=ddl), closing(sqlite3.connect(':memory:')) as db:
                db.execute(ddl)
                before = list(db.iterdump())
                with self.assertRaisesRegex(sqlite3.DatabaseError, 'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE'):
                    ensure_route_confirmation_schema(db, migrate_empty_legacy=True)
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

    def test_existing_v1_adds_indexes_and_expiry_queries_use_range_search(self):
        from core.memory.route_confirmation_schema import (
            CONFIRMED_EXPIRY_INDEX, CONFIRMED_FILTER, PENDING_EXPIRY_INDEX, PENDING_FILTER,
        )
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute(DDL[TABLE])
            ensure_route_confirmation_schema(db)
            for predicate, column, index in (
                (PENDING_FILTER, 'expires_at', PENDING_EXPIRY_INDEX),
                (CONFIRMED_FILTER, 'confirmed_at', CONFIRMED_EXPIRY_INDEX),
            ):
                with self.subTest(index=index):
                    plan = db.execute(f'''EXPLAIN QUERY PLAN SELECT candidate_id FROM {TABLE}
                        WHERE {predicate} AND {column} <= ? ORDER BY {column}, candidate_id LIMIT ?''',
                        (1000, 20)).fetchall()
                    self.assertTrue(any('SEARCH' in row[3] and index in row[3] for row in plan), plan)
                    self.assertFalse(any('TEMP B-TREE' in row[3] for row in plan), plan)

    def test_incompatible_index_rolls_back_additions(self):
        from core.memory.route_confirmation_schema import CONFIRMED_EXPIRY_INDEX

        with closing(sqlite3.connect(':memory:')) as db:
            db.execute(DDL[TABLE])
            db.execute(f'CREATE INDEX {CONFIRMED_EXPIRY_INDEX} ON {TABLE}(candidate_id)')
            before = list(db.iterdump())
            with self.assertRaisesRegex(sqlite3.DatabaseError, CONFIRMED_EXPIRY_INDEX):
                ensure_route_confirmation_schema(db)
            self.assertEqual(list(db.iterdump()), before)

    def test_incompatible_episode_permit_ddl_rolls_back_migration(self):
        from core.memory.route_confirmation_schema import OPEN_EPISODES

        with closing(sqlite3.connect(':memory:')) as db:
            db.execute(DDL[TABLE])
            db.execute(DDL[OPEN_EPISODES].replace('PRIMARY KEY', ''))
            before = list(db.iterdump())
            with self.assertRaisesRegex(sqlite3.DatabaseError, OPEN_EPISODES):
                ensure_route_confirmation_schema(db)
            self.assertEqual(list(db.iterdump()), before)

    def test_previous_episode_schema_adds_timestamp_without_guessing_age(self):
        from core.memory.route_confirmation_schema import OPEN_EPISODES, _PREVIOUS_EPISODE_DDL

        with closing(sqlite3.connect(':memory:')) as db:
            db.execute(_PREVIOUS_EPISODE_DDL)
            db.execute(f"INSERT INTO {OPEN_EPISODES} VALUES ('episode', 'memory', 'connection')")
            ensure_route_confirmation_schema(db)
            ensure_route_confirmation_schema(db)
            self.assertEqual(db.execute(f'SELECT episode_id, opened_at FROM {OPEN_EPISODES}').fetchone(),
                             ('episode', None))


class LegacyCandidateMigrationTests(TestCase):
    def test_exact_empty_variant_requires_explicit_migration_and_is_idempotent(self):
        from core.memory.route_confirmation_schema import _LEGACY_CANDIDATE_DDL

        with closing(sqlite3.connect(':memory:')) as db:
            db.execute(_LEGACY_CANDIDATE_DDL)
            before = list(db.iterdump())
            with self.assertRaisesRegex(sqlite3.DatabaseError, 'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE'):
                ensure_route_confirmation_schema(db)
            self.assertEqual(list(db.iterdump()), before)
            ensure_route_confirmation_schema(db, migrate_empty_legacy=True)
            verify_route_confirmation_schema(db)
            after = list(db.iterdump())
            ensure_route_confirmation_schema(db, migrate_empty_legacy=True)
            self.assertEqual(list(db.iterdump()), after)

    def test_legacy_with_rows_or_dependencies_is_preserved(self):
        from core.memory.route_confirmation_schema import _LEGACY_CANDIDATE_DDL

        for mutation in (
            f"INSERT INTO {TABLE} VALUES ('id','m','c','e','t','s','q','r','x',0,NULL,NULL)",
            f'CREATE INDEX extra ON {TABLE}(expires_at)',
            f'CREATE TRIGGER extra AFTER INSERT ON {TABLE} BEGIN SELECT 1; END',
            f'CREATE TABLE dependent (id TEXT REFERENCES {TABLE}(candidate_id))',
        ):
            with self.subTest(mutation=mutation), closing(sqlite3.connect(':memory:')) as db:
                db.execute(_LEGACY_CANDIDATE_DDL)
                db.execute(mutation)
                db.commit()
                before = list(db.iterdump())
                with self.assertRaisesRegex(sqlite3.DatabaseError, 'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE'):
                    ensure_route_confirmation_schema(db, migrate_empty_legacy=True)
                self.assertEqual(list(db.iterdump()), before)
