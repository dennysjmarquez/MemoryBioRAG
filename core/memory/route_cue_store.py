"""Optional experimental route evidence, separate from strict route storage."""
import re
import sqlite3

_TOKEN = re.compile(r'[^\W_]+', re.UNICODE)


def key(text: str) -> str:
    return ' '.join(_TOKEN.findall(text.casefold()))


def install_cues(conn: sqlite3.Connection) -> None:
    conn.execute('''CREATE TABLE IF NOT EXISTS provisional_route_cues_v1 (
        ruta TEXT NOT NULL, pregunta_declarada TEXT NOT NULL,
        fragmento TEXT NOT NULL, normalizado TEXT NOT NULL, sello TEXT NOT NULL,
        PRIMARY KEY (ruta, pregunta_declarada, normalizado))''')
    conn.execute('''CREATE INDEX IF NOT EXISTS provisional_route_cue_key_v1
                    ON provisional_route_cues_v1(normalizado)''')


def save_cues(conn, *, route, question, stamp, fragments):
    """Write inside the caller's confirmation transaction; no implicit commit."""
    install_cues(conn)
    conn.executemany('''INSERT OR IGNORE INTO provisional_route_cues_v1
                        VALUES (?, ?, ?, ?, ?)''',
                     ((route, question, text, key(text), stamp) for text in fragments if key(text)))


def matching_cues(conn, question, *, max_width=5):
    """Read exact contiguous cue matches, not an offer or an intent verdict.

    Punctuation delimits spans. Ignore revoked routes and rows without a parent.
    Use indexed point lookups; unrelated corpus growth cannot alter these rows.
    """
    if not question or len(question) > 1000:
        return []
    found = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                         ('provisional_route_cues_v1',)).fetchone()
    if not found:
        return []
    keys = set()
    for segment in re.split(r'[^\w\s]|_', question):
        words = key(segment).split()
        for start in range(len(words)):
            keys.update(' '.join(words[start:end])
                        for end in range(start + 1, min(len(words), start + max_width) + 1))
    rows = []
    for cue in sorted(keys):
        rows.extend(conn.execute('''SELECT c.ruta, r.destino, c.fragmento,
                                          c.pregunta_declarada, c.sello
            FROM provisional_route_cues_v1 c
            JOIN provisional_routes_shadow_v1 r ON r.referencia = c.ruta
            LEFT JOIN provisional_route_revocation_v1 v ON v.referencia = c.ruta
            WHERE c.normalizado = ? AND v.referencia IS NULL
            ORDER BY c.ruta, c.pregunta_declarada''', (cue,)))
    return rows
