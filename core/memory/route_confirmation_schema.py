"""Additive SQLite contract for explicit route confirmation; no runtime activation."""
import sqlite3

TABLE = 'route_confirmation_candidates_v1'
DDL = (f'''CREATE TABLE {TABLE} (
    candidate_id TEXT NOT NULL PRIMARY KEY,
    memory_identity TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    episode_id TEXT NOT NULL,
    target TEXT NOT NULL,
    stamp TEXT NOT NULL,
    failed_query TEXT,
    reformulation TEXT,
    context TEXT,
    created_at REAL NOT NULL,
    confirmed_at REAL,
    expires_at REAL NOT NULL,
    verdict TEXT CHECK(verdict IN ('confirmar', 'descartar')),
    outcome TEXT CHECK(outcome IN ('promoted', 'abstained', 'expired')),
    CHECK((verdict IS 'confirmar') = (confirmed_at IS NOT NULL)),
    CHECK(outcome IS NULL OR verdict IS 'confirmar' OR (outcome = 'expired' AND verdict IS NULL)),
    CHECK(
        (outcome IS NULL AND verdict IS NOT 'descartar'
         AND failed_query IS NOT NULL AND reformulation IS NOT NULL AND context IS NOT NULL)
        OR ((outcome IS NOT NULL OR verdict IS 'descartar')
         AND failed_query IS NULL AND reformulation IS NULL AND context IS NULL)
    )
)''',)
COLUMNS = {TABLE: (
    'candidate_id', 'memory_identity', 'connection_id', 'episode_id', 'target',
    'stamp', 'failed_query', 'reformulation', 'context', 'created_at', 'confirmed_at',
    'expires_at', 'verdict', 'outcome',
)}


def _definition(connection):
    return connection.execute(
        'SELECT type, sql FROM main.sqlite_schema WHERE name = ?', (TABLE,),
    ).fetchone()


def verify_route_confirmation_schema(connection):
    """Verify the canonical versioned definition without writing to the DB."""
    row = _definition(connection)
    columns = tuple(info[1] for info in connection.execute(f'PRAGMA main.table_xinfo({TABLE})'))
    # Verify constraints too, not only names; unknown DDL requires an explicit migration.
    if (row is None or row[0] != 'table' or columns != COLUMNS[TABLE]
            or row[1] != DDL[0]):
        raise sqlite3.DatabaseError(f'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE: {TABLE}')


def ensure_route_confirmation_schema(connection):
    """Prepare only this component, preserving any transaction owned by the caller."""
    own_transaction = not connection.in_transaction
    if own_transaction:
        connection.execute('BEGIN IMMEDIATE')
    savepoint_open = False
    try:
        connection.execute('SAVEPOINT biorag_route_confirmation_schema')
        savepoint_open = True
        if _definition(connection) is None:
            for statement in DDL:
                connection.execute(statement)
        verify_route_confirmation_schema(connection)
        connection.execute('RELEASE SAVEPOINT biorag_route_confirmation_schema')
        savepoint_open = False
        if own_transaction:
            connection.commit()
    except Exception:
        if savepoint_open:
            connection.execute('ROLLBACK TO SAVEPOINT biorag_route_confirmation_schema')
            connection.execute('RELEASE SAVEPOINT biorag_route_confirmation_schema')
        if own_transaction:
            connection.rollback()
        raise
