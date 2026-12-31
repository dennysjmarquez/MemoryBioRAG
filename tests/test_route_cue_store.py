import sqlite3

from core.memory.route_cue_store import matching_cues, save_cues


def test_optional_store_indexed_literal_lookup_and_revocation():
    db = sqlite3.connect(':memory:')
    assert matching_cues(db, 'Vidrio lunar') == []
    db.executescript('''CREATE TABLE provisional_routes_shadow_v1 (referencia TEXT, destino TEXT);
    CREATE TABLE provisional_route_revocation_v1 (referencia TEXT);
    INSERT INTO provisional_routes_shadow_v1 VALUES ('r1', 'target');''')
    save_cues(db, route='r1', question='¿Dónde quedó el vidrio lunar?', stamp='v1',
              fragments=['vidrio lunar'])
    expected = [('r1', 'target', 'vidrio lunar', '¿Dónde quedó el vidrio lunar?', 'v1')]
    assert matching_cues(db, 'Buscaba VIDRIO lunar, ¿dónde quedó?') == expected
    assert matching_cues(db, 'vidrio, lunar') == []
    db.executemany('INSERT INTO provisional_routes_shadow_v1 VALUES (?, ?)',
                   [(f'unrelated-{i}', f'other-{i}') for i in range(500)])
    assert matching_cues(db, 'vidrio lunar') == expected
    db.execute("INSERT INTO provisional_route_revocation_v1 VALUES ('r1')")
    assert matching_cues(db, 'vidrio lunar') == []


def test_cues_can_rollback_with_confirmation():
    db = sqlite3.connect(':memory:')
    db.execute('BEGIN')
    save_cues(db, route='r1', question='texto', stamp='v1', fragments=['texto'])
    db.rollback()
    assert matching_cues(db, 'texto') == []
