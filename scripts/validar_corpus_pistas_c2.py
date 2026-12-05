"""Validate and fingerprint separate MCP inputs and evaluator-only labels."""
import argparse
import hashlib
import json
from pathlib import Path


def validar(entradas, gold):
    if not isinstance(entradas, list) or not entradas or not isinstance(gold, list):
        raise ValueError('Se requieren listas de entradas y gold')
    def index(rows, fields):
        out = {}
        for row in rows:
            if not isinstance(row, dict) or set(row) != set(fields):
                raise ValueError('Campos inesperados o incompletos')
            key = row['id']
            if not isinstance(key, str) or not key.strip() or key in out:
                raise ValueError('ID vacío o repetido')
            out[key] = row
        return out
    inputs = index(entradas, ('id', 'episodio', 'idioma', 'query', 'sustantivos_clave'))
    labels = index(gold, ('id', 'evidencia', 'pistas', 'abstencion'))
    if inputs.keys() != labels.keys():
        raise ValueError('IDs distintos entre entradas y gold')
    for key, row in inputs.items():
        label = labels[key]
        if any(not isinstance(v, str) or not v.strip() for v in row.values()):
            raise ValueError(f'Entrada inválida: {key}')
        if type(label['abstencion']) is not bool or not isinstance(label['evidencia'], list) or not isinstance(label['pistas'], list):
            raise ValueError(f'Gold inválido: {key}')
        if label['abstencion'] != (not label['evidencia']) or (label['abstencion'] and label['pistas']):
            raise ValueError(f'Evidencia o pistas incompatibles con abstención: {key}')
        if any(not isinstance(v, str) or not v.strip() for v in label['pistas']):
            raise ValueError(f'Pistas inválidas: {key}')
        if any(not isinstance(v, dict) or set(v) != {'fuente', 'fragmento'} or
               any(not isinstance(t, str) or not t.strip() for t in v.values()) for v in label['evidencia']):
            raise ValueError(f'Evidencia sin fuente y fragmento: {key}')
    return dict(casos=len(inputs), episodios=len({x['episodio'] for x in inputs.values()}),
                idiomas=sorted({x['idioma'] for x in inputs.values()}))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('entradas', type=Path)
    p.add_argument('gold', type=Path)
    args = p.parse_args()
    raw = [path.read_bytes() for path in (args.entradas, args.gold)]
    result = validar(*(json.loads(chunk) for chunk in raw))
    result['sha256'] = dict(zip(('entradas', 'gold'), (hashlib.sha256(x).hexdigest() for x in raw)))
    print(json.dumps(result, indent=2))
