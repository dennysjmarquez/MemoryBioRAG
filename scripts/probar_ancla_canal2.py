"""Prueba de inferencia del Ciclo 3, sin cargar exámenes ni instalar un hook MCP."""
import hashlib
import json
from pathlib import Path
import sys
import sqlite3
from types import SimpleNamespace

CICLO = (Path(__file__).resolve().parents[1] / 'docs' / 'Mi neurona en el sistema'
         / 'neurona_sinaptica_estrella' / 'paso3_agujas' / 'ciclo_3')
HUELLAS = {
    'pesos_congelados_ciclo3.json': '92a5caf9b4f35bd27dfa888f04c9661f7a743533d827176f6ee5a12a61dcaf3a',
    'rareza_EV.json': 'd903258848822eb195374b8c111850ce0a3a803c6470cc9adc4a6bd67ca5de0c',
}


def cargar(nombre):
    datos = (CICLO / nombre).read_bytes()
    if hashlib.sha256(datos).hexdigest() != HUELLAS[nombre]:
        raise ValueError(f'Huella incorrecta: {nombre}')
    return json.loads(datos)


def main():
    sys.path.insert(0, str(CICLO))
    import ciclo3 as c

    np = c.np
    m = cargar('pesos_congelados_ciclo3.json')['modelo']
    prefijo = ['onehot:' + t for t in c.TIPOS_AUTO] + ['peso']
    agujas = ['C_tfidf', 'R_max', 'R_pistas', 'X_r0_max', 'X_r0_min', 'S_tem_idf', 'B_r0']
    if m['columnas'] != prefijo + agujas or m['tipo'] != 'lineal' or m['eps'] != 0:
        raise ValueError('Contrato de columnas o modelo incompatible')
    w, mu, sd = [np.asarray(m[k], dtype=float) for k in ('w', 'mu', 'sd')]
    if not all(x.shape == (17,) and np.isfinite(x).all() for x in (w, mu, sd)) or not (sd > 0).all():
        raise ValueError('Pesos o normalización inválidos')
    tabla = cargar('rareza_EV.json')

    def recuerdo(texto):
        return dict(contenido=texto, syn='', sk='', dims=[], bridges=[])

    rec = {'raiz': recuerdo('memoria simbólica persistente')}
    rec.update({f'v{i}': recuerdo('huerta jardín' if i < 5 else 'memoria simbólica persistente')
                for i in range(6)})
    candidatos = [(f'v{i}', 'co_semantica', 0.8) for i in range(6)]
    tipos = [t for _, t, _ in candidatos]

    def ordenar(datos, candidatos):
        x = c.phi({'A': 'raiz', 'cand': candidatos}, c.Rasgos(datos, tabla), agujas)
        if x.shape != (len(candidatos), 17) or not np.isfinite(x).all():
            raise ValueError('Rasgos incompatibles')
        return c.ordenar(dict(p={'w': w}, mu=mu, sd=sd, sigma=m['sigma']), x, 0)

    def servir(datos):
        orden = ordenar(datos, candidatos)
        return [candidatos[i][0] for i in c.mostrados(orden, tipos)]

    manual = [candidatos[i][0] for i in c.mostrados(range(6), tipos, False)]
    ancla = servir(rec)
    ampliado = dict(rec, **{f'aislado{i}': recuerdo('ruido') for i in range(1000)})
    if ancla != servir(ampliado) or len(ancla) != 5 or not set(ancla) <= {v for v, _, _ in candidatos}:
        raise RuntimeError('Falló invariancia o contrato de salida')
    sys.path.insert(0, str(CICLO.parents[4]))
    from core.memory.synapses import obtener_asociaciones_enriquecidas

    with sqlite3.connect(':memory:') as db:
        db.executescript("""
            CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, estado TEXT,
                peso_sinaptico REAL, contenido TEXT);
            CREATE TABLE sinapsis(origen TEXT, destino TEXT, peso REAL, tipo TEXT);
        """)
        db.executemany("INSERT INTO largo_plazo VALUES (?, 'activo', 1, ?)",
                       [(k, v['contenido']) for k, v in rec.items()])
        db.executemany('INSERT INTO sinapsis VALUES (?, ?, ?, ?)',
                       [('raiz', vecino, peso, tipo) for vecino, tipo, peso in candidatos])

        def rankear(raiz, pool):
            if raiz != 'raiz':
                raise ValueError('Raíz fuera de la sonda')
            filas = [(a['concepto'], a['tipo_sinapsis'], a['peso_crudo']) for a in pool]
            return [int(i) for i in ordenar(rec, filas)]

        def medir(**opciones):
            return [a['concepto'] for a in obtener_asociaciones_enriquecidas(
                SimpleNamespace(cursor=db.cursor()), ['raiz'], **opciones)['raiz']]

        historico = medir()
        estable = medir(estable_por_raiz=True)
        conectado = medir(ordenar_candidatos=rankear)
        if historico != manual or estable != manual or conectado != ancla or conectado[0] != 'v5':
            raise RuntimeError('Falló la paridad entre inferencia y salida del motor')
    print(json.dumps(dict(historico=historico, estable=estable, ancla=conectado,
                          N=[len(rec), len(ampliado)])))


if __name__ == '__main__':
    main()
