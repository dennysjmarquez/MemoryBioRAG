"""Versioned evidence for provisional routes. Never installed on search."""


def install(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS provisional_routes_shadow_v1 (
        referencia TEXT PRIMARY KEY, consulta TEXT NOT NULL, destino TEXT NOT NULL,
        origen TEXT NOT NULL, creado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS provisional_route_attempts_v1 (
        referencia TEXT NOT NULL, consulta TEXT NOT NULL, normalizada TEXT NOT NULL,
        destino TEXT NOT NULL, sello TEXT NOT NULL,
        PRIMARY KEY (referencia, normalizada), UNIQUE (destino, normalizada))''')
    conn.execute('''CREATE TABLE IF NOT EXISTS provisional_route_delivery_v1 (
        entrega TEXT PRIMARY KEY, ruta TEXT NOT NULL, destino TEXT NOT NULL,
        consulta TEXT NOT NULL, veredicto TEXT CHECK (veredicto IN ('acierto', 'rechazo')))''')
    conn.execute('''CREATE TABLE IF NOT EXISTS provisional_route_revocation_v1 (
        referencia TEXT PRIMARY KEY, revocada TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')

    conn.execute('''CREATE TABLE IF NOT EXISTS provisional_route_questions_v1 (
        pregunta TEXT NOT NULL, referencia TEXT NOT NULL, sello TEXT NOT NULL,
        PRIMARY KEY (pregunta, referencia))''')
    # v1 navigation chain: ordered intermediates only; the destination lives in
    # provisional_routes_shadow_v1.destino, never inside this array.
    conn.execute('''CREATE TABLE IF NOT EXISTS provisional_route_nodes_v1 (
        referencia TEXT NOT NULL, orden INTEGER NOT NULL, nodo TEXT NOT NULL,
        aporte TEXT NOT NULL, PRIMARY KEY (referencia, orden))''')
    conn.execute('CREATE INDEX IF NOT EXISTS provisional_attempt_pattern_v1 '
                 'ON provisional_route_attempts_v1(normalizada)')


def is_revoked(conn, reference):
    # Legacy copies have no revocations until an explicit write installs the table.
    present = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                           "AND name='provisional_route_revocation_v1'").fetchone()
    return bool(present and conn.execute(
        'SELECT 1 FROM provisional_route_revocation_v1 WHERE referencia=?', (reference,)
    ).fetchone())
