"""Blind selection and preflight for the eight-episode route protocol."""
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime


def timestamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError('Se requiere fecha histórica con zona horaria')
    return parsed


def select(pool, exposed):
    from scripts.experimentos.auditar_cortical_mcp import validate_cases, validate_fresh_cases
    from core.memory.cortical_selector import words

    validate_cases(pool)
    validate_cases(exposed)
    ordered = sorted(pool, key=lambda row: (timestamp(row['episode_at']), row['episode_id']))
    if len({row['episode_id'] for row in ordered}) != len(ordered):
        raise ValueError('Identificador de episodio repetido')
    chosen, targets = [], set()
    excluded = 0
    for row in ordered:
        if row['split'] != 'taught' or row['target'] in targets:
            continue
        try:
            validate_fresh_cases([row], exposed, min_taught=1)
        except ValueError:
            excluded += 1
            continue
        variants = [row['train']['text'], row['success'], row['heldout']['text']]
        keys = [tuple(words(text)) for text in variants]
        if not all(keys) or len(set(keys)) != 3 or not row['negatives']:
            continue
        chosen.append({key: value for key, value in row.items() if key not in ('episode_at', 'episode_id')})
        targets.add(row['target'])
        if len(chosen) == 8:
            break
    if len(chosen) != 8:
        raise ValueError('No hay ocho episodios elegibles')
    return chosen, excluded


def verify_targets(frozen, cases):
    with closing(sqlite3.connect(frozen.resolve().as_uri() + '?mode=ro', uri=True)) as conn:
        for row in cases:
            states = conn.execute('SELECT estado FROM largo_plazo WHERE concepto=?', (row['target'],)).fetchall()
            if states != [('activo',)]:
                raise ValueError('Banco inválido: objetivo ausente, ambiguo o inactivo')


def fingerprints(frozen, cases):
    serialized = json.dumps(cases, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    with frozen.open('rb') as source:
        return {'bank_sha256': hashlib.sha256(serialized).hexdigest(),
                'snapshot_sha256': hashlib.file_digest(source, 'sha256').hexdigest()}
