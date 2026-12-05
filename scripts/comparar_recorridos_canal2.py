"""Summarize paired evidence verification without dropping unsuccessful runs."""
import argparse
import itertools
import json
from pathlib import Path


def comparar(brazos):
    if len(brazos) < 2 or not all(isinstance(rows, dict) and rows for rows in brazos.values()):
        raise ValueError('Se requieren dos o más brazos con casos identificados')
    ids = set(next(iter(brazos.values())))
    for rows in brazos.values():
        if set(rows) != ids:
            raise ValueError('Los brazos deben tener exactamente los mismos casos')
        for row in rows.values():
            if type(row['verificado']) is not bool or type(row['llamadas']) is not int or row['llamadas'] < 1:
                raise ValueError('Resultado o número de llamadas inválido')
    metricas = {name: dict(casos=len(ids), verificados=sum(r['verificado'] for r in rows.values()),
                           llamadas_totales=sum(r['llamadas'] for r in rows.values()))
                for name, rows in brazos.items()}
    pares = {}
    for (a, x), (b, y) in itertools.combinations(brazos.items(), 2):
        gana = [i for i in sorted(ids) if y[i]['verificado'] and not x[i]['verificado']]
        pierde = [i for i in sorted(ids) if x[i]['verificado'] and not y[i]['verificado']]
        comunes = [i for i in sorted(ids) if x[i]['verificado'] and y[i]['verificado']]
        pares[f'{a} → {b}'] = dict(gana=gana, pierde=pierde,
            delta_llamadas_en_aciertos_comunes={i: y[i]['llamadas'] - x[i]['llamadas'] for i in comunes})
    return dict(metricas=metricas, pares=pares)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capturas', type=Path)
    args = p.parse_args()
    print(json.dumps(comparar(json.loads(args.capturas.read_text(encoding='utf-8'))), ensure_ascii=False, indent=2))
