import sqlite3

from core.memory.shadow_bridge import ShadowBridge


def test_partial_evidence_and_independent_cues():
    with sqlite3.connect(':memory:') as db:
        db.executescript('''
            CREATE TABLE largo_plazo(concepto, estado);
            CREATE TABLE concept_hub_bridges(hub_id, bridge_text);
            CREATE TABLE concept_hubs(hub_id, canonical_node);
            CREATE TABLE sinapsis(origen,destino,peso);
            INSERT INTO largo_plazo VALUES ('raiz','activo'), ('vecino','activo');
            INSERT INTO concept_hubs VALUES ('h','raiz');
            INSERT INTO concept_hub_bridges VALUES ('h','minino doméstico');
            INSERT INTO sinapsis VALUES ('raiz','vecino',1);
        ''')
        result = ShadowBridge(db).search('minino doméstico lejano minino')
        assert result['candidates'] == [
            {'id': 'raiz', 'supports': {'minino': ['hub'], 'doméstico': ['hub']}, 'missing': ['lejano']},
            {'id': 'vecino', 'supports': {'minino': ['hub→raiz→grafo'], 'doméstico': ['hub→raiz→grafo']},
             'missing': ['lejano']},
        ]
        assert result['inspected'] == 4
