"""Isolated lexical graft replay. --db requires a JSON case specification (--cases)."""
import argparse
from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.lexical_learning import ensenar_expresion, resolver_formas_aprendidas, normalizar_expresion
from core.memory_store import SQLiteMemoryBioRAG

MODES = ('baseline', 'graft', 'unrelated', 'collision')
FILLER = 32


def backup(source, target):
    with closing(sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)) as src:
        with closing(sqlite3.connect(target)) as dst:
            src.backup(dst)


@contextmanager
def store(path):
    db = SQLiteMemoryBioRAG(str(path))
    try:
        yield db
    finally:
        db.conn.close()


def fixture(path):
    with store(path) as db:
        db.percibir_corto_plazo('incidente_f417', 'El clon temporal falló por almacenamiento agotado.')
        db.consolidar_concepto('incidente_f417')
    return [{'target': 'incidente_f417', 'expression': 'sin capacidad', 'queries': [
        {'kind': 'alias', 'text': 'sin capacidad'},
        {'kind': 'new_overlap', 'text': 'la máquina se quedó sin capacidad'},
        {'kind': 'new_disjoint', 'text': 'no cabía nada más'},
        {'kind': 'negative', 'text': 'capacidad de batería'},
        {'kind': 'negative', 'text': 'la batería quedó sin capacidad'}]}]


def measure(db, text, target):
    lexical_selects = vm_ticks = 0
    def trace(sql):
        nonlocal lexical_selects
        normalized = sql.strip().lower()
        if normalized.startswith('select') and 'lexical_form_index' in normalized:
            lexical_selects += 1
    def progress():
        nonlocal vm_ticks
        vm_ticks += 1
        return 0
    db.conn.set_trace_callback(trace)
    db.conn.set_progress_handler(progress, 100)
    start = perf_counter_ns()
    try:
        hits = resolver_formas_aprendidas(db, text)
    finally:
        lexical_ms = (perf_counter_ns() - start) / 1e6
        db.conn.set_trace_callback(None)
        db.conn.set_progress_handler(None, 0)
    db.last_todos = []
    start = perf_counter_ns()
    ranked, _ = db.buscar_por_frase(text, limite=5, ignore_peso_sinaptico=True)
    top = [r[0] for r in ranked]
    return dict(top5=top, target_top5=target in top,
                target_pool=target in top or any(r[1] == target for r in db.last_todos),
                lexical_target=any(h['canonical_concept'] == target for h in hits),
                lexical_rows=len(hits), lexical_selects=lexical_selects, lexical_vm_ticks_100=vm_ticks,
                lexical_ms=round(lexical_ms, 4), engine_ms=round((perf_counter_ns()-start)/1e6, 4))


def run(source, cases, tmp):
    for i, case in enumerate(cases):
        target, expression = case['target'], case['expression']
        kinds = {q['kind'] for q in case['queries']}
        require = {'alias', 'negative'}
        if not require <= kinds or not kinds & {'new_overlap', 'new_disjoint'}:
            raise ValueError('Each case needs alias, negative and a held-out formulation')
        for j, query in enumerate(case['queries']):
            text, kind = query['text'], query['kind']
            same = normalizar_expresion(expression) == normalizar_expresion(text)
            if same != (kind == 'alias'):
                raise ValueError('Only the alias query may repeat the taught form')
            arms = {}
            for mode in MODES:
                path = tmp / f'{i}-{j}-{mode}.db'
                backup(source, path)
                with store(path) as db:
                    if db.conn.execute('SELECT 1 FROM largo_plazo WHERE concepto=?', (target,)).fetchone() is None:
                        raise ValueError(f'Unknown target: {target}')
                    if mode != 'baseline':
                        if not ensenar_expresion(db, expression, target, source='explicit_user',
                                                 provenance='isolated_replay', state='explicit')['ok']:
                            raise ValueError('Failed to teach target expression')
                    if mode in ('unrelated', 'collision'):
                        nodes = [f'graft_fixture_filler_{i}_{k}' for k in range(FILLER)]
                        db.conn.executemany("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES (?,?,'activo')",
                                            [(node, 'qzvxw plmzx') for node in nodes])
                        db.conn.commit()
                        for k, node in enumerate(nodes):
                            form = expression if mode == 'collision' else f'qzvxw plmzx {k}'
                            if not ensenar_expresion(db, form, node, state='explicit')['ok']:
                                raise ValueError('Failed to teach filler expression')
                    arms[mode] = measure(db, text, target)
                path.unlink()
            print(json.dumps(dict(case=i, kind=kind, arms=arms,
                                  invariant_unrelated=arms['graft']['top5']==arms['unrelated']['top5'],
                                  invariant_collision=arms['graft']['top5']==arms['collision']['top5']),
                             ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path)
    parser.add_argument('--cases', type=Path)
    args = parser.parse_args()
    if bool(args.db) != bool(args.cases):
        parser.error('--db and --cases must be supplied together')
    with TemporaryDirectory(prefix='biorag-graft-') as directory:
        tmp = Path(directory)
        source = tmp / 'source.db'
        if args.db:
            backup(args.db, source)
            cases = json.loads(args.cases.read_text(encoding='utf-8'))
        else:
            cases = fixture(source)
        run(source, cases, tmp)


if __name__ == '__main__':
    main()
