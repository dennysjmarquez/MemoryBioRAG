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
