"""Opt-in inference with the frozen C3 feature implementation."""
import hashlib
import importlib
import json
import sys
from functools import lru_cache
from pathlib import Path

_CICLO = (Path(__file__).resolve().parents[2] / 'docs' / 'Mi neurona en el sistema'
          / 'neurona_sinaptica_estrella' / 'paso3_agujas' / 'ciclo_3')
_HASHES = {
    'pesos_congelados_ciclo3.json': '92a5caf9b4f35bd27dfa888f04c9661f7a743533d827176f6ee5a12a61dcaf3a',
    'rareza_EV.json': 'd903258848822eb195374b8c111850ce0a3a803c6470cc9adc4a6bd67ca5de0c',
}
_FEATURES = ['C_tfidf', 'R_max', 'R_pistas', 'X_r0_max', 'X_r0_min', 'S_tem_idf', 'B_r0']


@lru_cache(maxsize=1)
def _load():
    artifacts = {}
    for name, expected in _HASHES.items():
        data = (_CICLO / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError('Invalid C3 artifact checksum')
        artifacts[name] = json.loads(data)
    original = sys.path[:]
    try:
        sys.path.insert(0, str(_CICLO))
        c = importlib.import_module('ciclo3')
    finally:
        sys.path[:] = original
    m = artifacts['pesos_congelados_ciclo3.json']['modelo']
    if (m['columnas'] != ['onehot:' + t for t in c.TIPOS_AUTO] + ['peso'] + _FEATURES
            or m['tipo'] != 'lineal' or m['eps'] != 0):
        raise ValueError('Invalid C3 model contract')
    w, mu, sd = (c.np.asarray(m[k], dtype=float) for k in ('w', 'mu', 'sd'))
    if not all(a.shape == (17,) and c.np.isfinite(a).all() for a in (w, mu, sd)) or not (sd > 0).all():
        raise ValueError('Invalid C3 coefficients')
    return c, dict(p={'w': w}, mu=mu, sd=sd, sigma=m['sigma']), artifacts['rareza_EV.json']


def _records(cursor, names):
    records = {}
    # Bounded bind count on older SQLite builds; no global graph scans.
    for start in range(0, len(names), 400):
        batch = names[start:start + 400]
        marks = ','.join('?' for _ in batch)
        for key, text, syn, sk, state in cursor.execute(
            f"SELECT concepto, contenido, COALESCE(sinonimos,''), "
            f"COALESCE(sustantivos_clave_exactos,sustantivos_clave,''),estado "
            f"FROM largo_plazo WHERE concepto IN ({marks})", batch):
            records[key] = dict(contenido=text or '', syn=syn, sk=sk, estado=state, dims=[], bridges=[])
        for key, name, axis, auto in cursor.execute(
            f"SELECT lpd.concepto,d.name,t.nombre,COALESCE(d.auto_generada,0) "
            f"FROM largo_plazo_dimensiones lpd JOIN dimensiones_semanticas d ON d.id=lpd.dimension_id "
            f"JOIN tipos_dimension t ON t.id=d.tipo_id WHERE lpd.concepto IN ({marks})", batch):
            records[key]['dims'].append((name, axis, int(auto)))
        # Match C3's prefix stripping, including when a concept itself starts with hub_.
        for hub, text in cursor.execute(
            f"SELECT hub_id,bridge_text FROM concept_hub_bridges WHERE hub_id IN ({marks},{marks})",
            batch + ['hub_' + key for key in batch]):
            key = hub[4:] if hub.startswith('hub_') else hub
            if key in batch:
                records[key]['bridges'].append(text or '')
    if set(records) != set(names):
        raise ValueError('Incomplete C3 hydration')
    for row in records.values():
        row['dims'].sort()
        row['bridges'].sort()
    return records


def rank(cursor, root, pool, *, omitir_aguja=None):
    c, model, rarity = _load()
    candidates = [(a['concepto'], a['tipo_sinapsis'], a['peso_crudo']) for a in pool]
    records = _records(cursor, [root] + [v for v, _, _ in candidates])
    x = c.phi({'A': root, 'cand': candidates}, c.Rasgos(records, rarity), _FEATURES)
    if x.shape != (len(pool), 17) or not c.np.isfinite(x).all():
        raise ValueError('Invalid C3 features')
    if omitir_aguja is not None:
        # Solo laboratorio: anular la contribución centrada, sin cambiar pesos.
        j = 10 + _FEATURES.index(omitir_aguja)
        x[:, j] = model['mu'][j]
    manual = [i for i, (_, t, _) in enumerate(candidates) if t in c.MANUALES]
    return manual + [int(i) for i in c.ordenar(model, x, 0) if candidates[i][1] not in c.MANUALES]
