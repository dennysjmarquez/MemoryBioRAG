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
