"""Additive SQLite contract for explicit route confirmation; no runtime activation."""
import sqlite3

TABLE = 'route_confirmation_candidates_v1'
PILOT = 'route_pilot_evidence_v1'
OPEN_EPISODES = 'route_confirmation_open_episodes_v1'
# Exact unpublished development schema. It cannot supply verdict timestamps.
_LEGACY_CANDIDATE_DDL = f'''CREATE TABLE {TABLE} (
    candidate_id TEXT NOT NULL PRIMARY KEY,
    memory_identity TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    episode_id TEXT NOT NULL,
    target TEXT NOT NULL,
    stamp TEXT NOT NULL,
    failed_query TEXT NOT NULL,
    reformulation TEXT NOT NULL,
    context TEXT NOT NULL,
    expires_at REAL NOT NULL,
    verdict TEXT CHECK(verdict IN ('confirmar', 'descartar')),
    outcome TEXT CHECK(outcome IN ('promoted', 'abstained')),
    CHECK(outcome IS NULL OR (verdict IS NOT NULL AND verdict = 'confirmar'))
)'''
_PREVIOUS_EPISODE_DDL = f'''CREATE TABLE {OPEN_EPISODES} (
    episode_id TEXT NOT NULL PRIMARY KEY,
    memory_identity TEXT NOT NULL,
    connection_id TEXT NOT NULL
)'''
_TIMESTAMPED_EPISODE_DDL = _PREVIOUS_EPISODE_DDL[:-1] + ', opened_at REAL)'
# Match SQLite's exact ADD COLUMN representation for both fresh and upgraded v1.
DDL = {
    PILOT: f'''CREATE TABLE {PILOT} (
    candidate_id TEXT NOT NULL PRIMARY KEY,
    mode TEXT NOT NULL CHECK(mode IN ('sombra', 'promocion')),
    decision TEXT NOT NULL CHECK(decision IN ('confirmar', 'descartar')),
    evidence TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK(outcome IN ('sombra', 'descartada', 'pendiente', 'promovida', 'abstenida')),
    shown INTEGER NOT NULL DEFAULT 0 CHECK(shown >= 0),
    incorrect INTEGER NOT NULL DEFAULT 0 CHECK(incorrect IN (0,1))
)''',
    OPEN_EPISODES: _TIMESTAMPED_EPISODE_DDL[:-1] + ', lock_owner TEXT)',
    TABLE: f'''CREATE TABLE {TABLE} (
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
)'''
}
PENDING_EXPIRY_INDEX = 'idx_route_confirmation_pending_expiry_v1'
CONFIRMED_EXPIRY_INDEX = 'idx_route_confirmation_confirmed_expiry_v1'
PENDING_FILTER = 'verdict IS NULL AND outcome IS NULL'
CONFIRMED_FILTER = "verdict = 'confirmar' AND outcome IS NULL"
INDEX_DDL = {
    PENDING_EXPIRY_INDEX: f'CREATE INDEX {PENDING_EXPIRY_INDEX} ON {TABLE}'
    f'(expires_at, candidate_id) WHERE {PENDING_FILTER}',
    CONFIRMED_EXPIRY_INDEX: f'CREATE INDEX {CONFIRMED_EXPIRY_INDEX} ON {TABLE}'
    f'(confirmed_at, candidate_id) WHERE {CONFIRMED_FILTER}',
}
COLUMNS = {PILOT: ('candidate_id', 'mode', 'decision', 'evidence', 'outcome', 'shown', 'incorrect'), TABLE: (
    'candidate_id', 'memory_identity', 'connection_id', 'episode_id', 'target',
    'stamp', 'failed_query', 'reformulation', 'context', 'created_at', 'confirmed_at',
    'expires_at', 'verdict', 'outcome',
), OPEN_EPISODES: ('episode_id', 'memory_identity', 'connection_id', 'opened_at', 'lock_owner')}


def _definition(connection, name=TABLE):
    return connection.execute(
        'SELECT type, sql FROM main.sqlite_schema WHERE name = ?', (name,),
    ).fetchone()


def verify_route_confirmation_schema(connection):
    """Verify the canonical versioned definition without writing to the DB."""
    for name, ddl in DDL.items():
        row = _definition(connection, name)
        columns = tuple(info[1] for info in connection.execute(f'PRAGMA main.table_xinfo({name})'))
        if row is None or tuple(row) != ('table', ddl) or columns != COLUMNS[name]:
            raise sqlite3.DatabaseError(f'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE: {name}')

    for name, ddl in INDEX_DDL.items():
        index = _definition(connection, name)
        if index is None or tuple(index) != ('index', ddl):
            raise sqlite3.DatabaseError(f'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE: {name}')


def _replace_empty_legacy_candidates(connection):
    # Do not implicitly discard auxiliary objects or accept foreign references.
    associated = connection.execute(
        "SELECT 1 FROM main.sqlite_schema WHERE tbl_name = ? "
        "AND type IN ('index', 'trigger') AND sql IS NOT NULL LIMIT 1", (TABLE,),
    ).fetchone()
    referenced = connection.execute(
        "SELECT 1 FROM main.sqlite_schema AS s "
        "JOIN pragma_foreign_key_list(s.name, 'main') AS fk "
        "WHERE s.type = 'table' AND fk.[table] = ? COLLATE NOCASE LIMIT 1", (TABLE,),
    ).fetchone()
    occupied = connection.execute(f'SELECT 1 FROM main.{TABLE} LIMIT 1').fetchone()
    if associated or referenced or occupied:
        raise sqlite3.DatabaseError(f'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE: {TABLE}')
    connection.execute(f'DROP TABLE main.{TABLE}')
    connection.execute(DDL[TABLE])


def ensure_route_confirmation_schema(connection, *, migrate_empty_legacy=False):
    """Prepare only this component, preserving any transaction owned by the caller."""
    own_transaction = not connection.in_transaction
    if own_transaction:
        connection.execute('BEGIN IMMEDIATE')
    savepoint_open = False
    try:
        connection.execute('SAVEPOINT biorag_route_confirmation_schema')
        savepoint_open = True
        for name, ddl in DDL.items():
            definition = _definition(connection, name)
            if definition is None:
                connection.execute(ddl)
            elif name == TABLE and tuple(definition) != ('table', ddl):
                if not migrate_empty_legacy or tuple(definition) != ('table', _LEGACY_CANDIDATE_DDL):
                    raise sqlite3.DatabaseError(f'ROUTE_CONFIRMATION_SCHEMA_INCOMPATIBLE: {TABLE}')
                _replace_empty_legacy_candidates(connection)
            elif name == OPEN_EPISODES and tuple(definition) == ('table', _PREVIOUS_EPISODE_DDL):
                connection.execute(f'ALTER TABLE {OPEN_EPISODES} ADD COLUMN opened_at REAL')
            if name == OPEN_EPISODES and definition is not None and tuple(definition) in (
                ('table', _PREVIOUS_EPISODE_DDL), ('table', _TIMESTAMPED_EPISODE_DDL),
            ):
                connection.execute(f'ALTER TABLE {OPEN_EPISODES} ADD COLUMN lock_owner TEXT')
        for name, ddl in INDEX_DDL.items():
            if _definition(connection, name) is None:
                connection.execute(ddl)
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
