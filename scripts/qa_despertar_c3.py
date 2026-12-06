"""Auditoría pareada de despertar y C3; no modifica el snapshot ni prueba MCP."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.memory.anchor_c2 import _load
from core.memory.synapses import expandir_contexto_vecinos
from core.memory_store import SQLiteMemoryBioRAG


def audit(snapshot):
    manual = set(_load()[0].MANUALES)
    with TemporaryDirectory(prefix="qa-despertar-") as tmp:
        db = Path(tmp) / "snapshot.db"
        shutil.copyfile(snapshot, db)
        source = SQLiteMemoryBioRAG(db_path=str(db))
        store = SQLiteMemoryBioRAG(db_path=":memory:")
        try:
            roots = source.conn.execute('''
                SELECT DISTINCT r.concepto FROM sinapsis s
                JOIN largo_plazo r ON r.concepto IN (s.origen,s.destino)
                JOIN largo_plazo d ON d.concepto = CASE
                    WHEN r.concepto=s.origen THEN s.destino ELSE s.origen END
                WHERE r.estado='activo' AND d.estado='dormido' ORDER BY 1
            ''').fetchall()
            dormant = {n for n, in source.conn.execute(
                "SELECT concepto FROM largo_plazo WHERE estado='dormido'")}
            report = dict(dormidos=len(dormant), raices=len(roots),
                          raices_con_despertar=0, dormidos_distintos_despertados=0,
                          raices_con_cambio_c3=0, raices_con_dormido_en_c3=0,
                          raices_con_perdida_c3=0, raices_con_perdida_manual=0)
            awakened = set()
            for root, in roots:
                arms = {}
                for mode in ('activos', 'profundo'):
                    source.conn.backup(store.conn)
                    seed = store.conn.execute('''SELECT concepto, contenido,
                        peso_sinaptico, estado, 1.0, asociaciones FROM largo_plazo
                        WHERE concepto=?''', (root,)).fetchone()
                    expandir_contexto_vecinos(store, [seed], depth=1, profundidad=mode)
                    rows = store.obtener_asociaciones_enriquecidas([root], ancla_c3=True)
                    top = [(r['concepto'], r['tipo_sinapsis']) for r in rows.get(root, [])]
                    woke = dormant - {n for n, in store.conn.execute(
                        "SELECT concepto FROM largo_plazo WHERE estado='dormido'")}
                    arms[mode] = top, woke
                normal, normal_woke = arms['activos']
                deep, woke = arms['profundo']
                if normal_woke:
                    raise RuntimeError('El control activo despertó vecinos')
                losses = set(normal) - set(deep)
                awakened.update(woke)
                report['raices_con_despertar'] += bool(woke)
                report['raices_con_cambio_c3'] += normal != deep
                report['raices_con_dormido_en_c3'] += any(n in woke for n, _ in deep)
                report['raices_con_perdida_c3'] += bool(losses)
                report['raices_con_perdida_manual'] += any(t in manual for _, t in losses)
            report['dormidos_distintos_despertados'] = len(awakened)
            return report
        finally:
            store.conn.close()
            source.conn.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.snapshot), indent=2))
