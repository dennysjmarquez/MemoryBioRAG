"""Compara tres salidas pareadas del canal 2. No lee DB ni exámenes.

Entrada JSON: lista de objetos id, idioma, objetivo, elegibles, historico,
estable, ancla. Los últimos cuatro campos son listas de conceptos ordenados
(elegibles es el conjunto previo al corte compartido por estable y ancla).
"""
import argparse
from collections import defaultdict
import json
from math import log2
from pathlib import Path

MODOS = ('historico', 'estable', 'ancla')


def comparar(casos):
    if not isinstance(casos, list) or not casos:
        raise ValueError('Se requiere una lista no vacía de casos pareados')
    grupos = defaultdict(list)
    vistos = set()
    for caso in casos:
        if not isinstance(caso, dict) or any(not isinstance(caso.get(k), str) or not caso[k]
                                             for k in ('id', 'idioma', 'objetivo')):
            raise ValueError('Caso sin identidad, idioma u objetivo válido')
        idioma, cid, objetivo = (caso[k] for k in ('idioma', 'id', 'objetivo'))
        if (idioma, cid) in vistos:
            raise ValueError(f'Caso duplicado: {idioma}/{cid}')
        vistos.add((idioma, cid))
        for k in ('elegibles', *MODOS):
            xs = caso.get(k)
            if (not isinstance(xs, list) or any(not isinstance(x, str) or not x for x in xs)
                    or len(xs) != len(set(xs)) or (k != 'elegibles' and len(xs) > 5)):
                raise ValueError(f'Lista inválida: {idioma}/{cid}/{k}')
        elegibles = set(caso['elegibles'])
        if any(not set(caso[k]) <= elegibles for k in ('estable', 'ancla')):
            raise ValueError(f'Salida fuera del pool experimental: {idioma}/{cid}')
        puestos = {k: caso[k].index(objetivo) + 1 if objetivo in caso[k] else None for k in MODOS}
        grupos[idioma].append(dict(id=cid, elegible=objetivo in elegibles, puestos=puestos))

    informe = {}
    for idioma, filas in sorted(grupos.items()):
        filas.sort(key=lambda f: f['id'])
        n = len(filas)
        metricas = {}
        for modo in MODOS:
            ps = [f['puestos'][modo] for f in filas]
            # One binary gold target per row. Treat unjudged positions as
            # non-hits for these diagnostics; not graded/multi-label precision.
            metricas[modo] = dict(P5_objetivo=sum(p is not None for p in ps) / (5 * n),
                                  NDCG5_objetivo=sum(1 / log2(p + 1) for p in ps if p is not None) / n,
                                  R1=sum(p == 1 for p in ps) / n,
                                  R5=sum(p is not None for p in ps) / n,
                                  MRR5=sum(1 / p for p in ps if p is not None) / n)
        cambios = {}
        for a, b in zip(MODOS, MODOS[1:]):
            pares = [(f['id'], f['puestos'][a], f['puestos'][b]) for f in filas]
            cambios[f'{a}_a_{b}'] = dict(
                gana_top1=[i for i, x, y in pares if x != 1 and y == 1],
                pierde_top1=[i for i, x, y in pares if x == 1 and y != 1],
                entra_top5=[i for i, x, y in pares if x is None and y is not None],
                sale_top5=[i for i, x, y in pares if x is not None and y is None],
            )
        informe[idioma] = dict(n=n, fuera_pool=[f['id'] for f in filas if not f['elegible']],
                               metricas=metricas, cambios=cambios, casos=filas)
    return informe


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capturas', type=Path)
    args = p.parse_args()
    print(json.dumps(comparar(json.loads(args.capturas.read_text(encoding='utf-8'))), indent=2))
