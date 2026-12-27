"""Disposable node-route lab. Run with python -m scripts.experimentos.ensayo_nodo_sinaptico."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import unicodedata

ROOT = Path('.venv/ensayo-nodo-sinaptico')
DB = ROOT / 'laboratorio.db'


def seed():
    from core.memory_store import SQLiteMemoryBioRAG
    ROOT.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        raise SystemExit('El laboratorio ya existe; no se sobrescribe.')
    SQLiteMemoryBioRAG(str(DB)).cerrar_sistema()
    catalog = ['# Catálogo ciego del laboratorio', '',
               'Elige un recuerdo y formula tu pregunta con tus palabras. No envíes el ID ni la ficha.', '']
    with closing(sqlite3.connect(DB)) as db, db:
        db.executescript('''CREATE TABLE lab_search(id INTEGER PRIMARY KEY, args TEXT, shown TEXT);
        CREATE TABLE lab_route(nombre TEXT PRIMARY KEY, destino TEXT, huella TEXT, retirada INTEGER DEFAULT 0);''')
        for work, outcome, alias in [('despacho', 'priorizar entregas demoradas', 'reparto distribución'),
            ('inventario', 'detectar faltantes de repuestos', 'existencias almacén'),
            ('archivo', 'recuperar actas extraviadas', 'documentación registros'),
            ('riego', 'evitar inundar los semilleros', 'irrigación cultivo'),
            ('iluminación', 'mantener encendidos los pasillos', 'luminarias luces'),
            ('transporte', 'coordinar trasbordos nocturnos', 'movilidad traslado')]:
            for place in ('Puerto', 'Sierra', 'Valle', 'Bosque', 'Delta', 'Costa', 'Isla', 'Llanura', 'Estepa', 'Bahía'):
                for detail in ('balanza', 'campana', 'espejo', 'imán', 'brújula'):
                    key = f'{work}_{place}_{detail}'.lower()
                    clue = f'protocolo {work} {place} {detail}'
                    db.executemany('INSERT INTO largo_plazo(concepto,contenido,sinonimos,sustantivos_clave) VALUES (?,?,?,?)', [
                        (key, f'En {place}, el equipo de {work} adoptó {detail} para {outcome}.',
                         f'{clue}, {alias}', f'{work},{place},{detail}'),
                        ('bitacora_'+key, f'Bitácora de {work} en {place}: siguieron la pista «{clue}».',
                         f'incidencia, revisión, {alias}', f'bitácora,{work},{place}'),
                    ])
                    catalog.append(f'- **{key}** — {place}: usar {detail} para {outcome}.')
    Path('catalogo-ensayo-sinaptico.md').write_text('\n'.join(catalog)+'\n', encoding='utf-8')


def words(text):
    return set(re.findall(r'[^\W\d_]{3,}', text.casefold())) - set('para que con del las los una por como fue este esa sobre cuál donde qué'.split())



def tokens(text):
    normalized = unicodedata.normalize('NFKD', text.casefold())
    return re.findall(r'[^\W\d_]+', ''.join(c for c in normalized if not unicodedata.combining(c)))


def match_bridge(query, bridge):
    # All three signals must come from the incoming question, never the champion.
    # The negative domain is an explicit guard for this laboratory case only.
    q = set(tokens(query))
    return (all(q.intersection(group) for group in bridge['grupos'])
            and not q.intersection(bridge['exclusiones']))

ROLES = ('contexto', 'intencion', 'distintiva')


def contains(text, phrase):
    source, needle = tokens(text), tokens(phrase)
    return bool(needle) and any(source[i:i+len(needle)] == needle
                                for i in range(len(source) - len(needle) + 1))


def inputs(call):
    return [call['query'], *(call.get('parafrasis') or []), *(call.get('sinonimos') or [])]


def capture_bridge(steps, calls, declared):
    first = calls[0].get('pregunta') or calls[0]['query']
    if set(declared) != set(ROLES):
        raise ValueError('Declara contexto, intención y señal distintiva')
    groups = {}
    for role in ROLES:
        phrase = declared[role]
        if not contains(first, phrase):
            raise ValueError(f'Señal {role} ausente en la pregunta inicial')
        groups[role] = [phrase]
    if len({tuple(tokens(v[0])) for v in groups.values()}) != len(ROLES):
        raise ValueError('Las señales deben ser distintas')
    observed = []
    for step, before, after in zip(steps, calls, calls[1:]):
        pair = step.get('puente')
        if pair is None:
            continue
        role, old, new = (pair[key] for key in ('rol', 'antes', 'despues'))
        if (role not in groups or tokens(old) == tokens(new)
                or not any(contains(t, old) for t in inputs(before))
                or not any(contains(t, new) for t in inputs(after))):
            raise ValueError('Puente no respaldado por las consultas consecutivas')
        if not any(tokens(old) == tokens(v) for v in groups[role]):
            raise ValueError('El puente no parte de una señal registrada para ese rol')
        if not any(tokens(new) == tokens(v) for v in groups[role]):
            groups[role].append(new)
        observed.append(dict(rol=role, antes=old, despues=new, siguiente=step['siguiente']))
    if not observed:
        raise ValueError('Falta al menos un puente observado')
    return dict(senales=groups, equivalencias_observadas=observed)


def match_captured(query, bridge):
    return all(any(contains(query, phrase) for phrase in bridge['senales'][role]) for role in ROLES)


def search(args):
    from core.memory_store import SQLiteMemoryBioRAG
    store = SQLiteMemoryBioRAG(str(DB))
    try:
        rows, _ = store.buscar_por_frase(args.query, limite=5,
            parafrasis_list=(args.parafrasis + args.sinonimos) or None, sustantivos_clave_boost=args.sustantivos)
    finally:
        store.cerrar_sistema()
    shown = {r[0]: r[1] for r in rows}
    query = {k: getattr(args,k) for k in ('query','pregunta','parafrasis','sustantivos','sinonimos')}
    query['sesion'] = getattr(args, 'sesion', None)
    offer = []
    with closing(sqlite3.connect(DB)) as db, db:
        ref = db.execute('INSERT INTO lab_search(args,shown) VALUES (?,?)',
                         (json.dumps(query),json.dumps(shown))).lastrowid
        if args.rutas:
            q = words(args.query)
            matched = []
            for name, target, raw in db.execute('SELECT nombre,destino,huella FROM lab_route WHERE retirada=0'):
                h = json.loads(raw)
                phrases = [name] + [v for step in h['busquedas'] for val in step.values()
                    for v in (val if isinstance(val, list) else [val]) if v] + [p['pista'] for p in h['saltos']]
                if (match_captured(args.query, h['captura']) if 'captura' in h else
                        match_bridge(args.query, h['puente']) if 'puente' in h else
                        q and any(len(q & words(t)) >= 2 and q <= words(t) for t in phrases)):
                    matched.append((name,target))
            if len({t for _,t in matched}) == 1:
                name,target = matched[0]
                row = db.execute("SELECT contenido FROM largo_plazo WHERE concepto=? AND estado='activo'",(target,)).fetchone()
                if row and target not in shown:
                    offer = [dict(concepto=target, contenido=row[0], ruta=name)]
    return dict(referencia=ref, resultados=[dict(concepto=k, contenido=v) for k,v in shown.items()], aporte_ruta=offer)


def feedback(args):
    with closing(sqlite3.connect(DB)) as db, db:
        declaration = json.loads(Path(args.saltos).read_text(encoding='utf-8'))
        steps = declaration['saltos']
        if not args.si_era_ese or not steps:
            raise ValueError('Se necesita confirmación explícita y al menos un salto útil')
        refs = [args.inicio] + [p['siguiente'] for p in steps]
        if refs != sorted(set(refs)):
            raise ValueError('El recorrido debe estar en orden')
        calls = [db.execute('SELECT args,shown FROM lab_search WHERE id=?',(r,)).fetchone() for r in refs]
        if not all(calls) or args.destino not in json.loads(calls[-1][1]) or args.destino in json.loads(calls[0][1]):
            raise ValueError('Se requiere recuperación final y que no saliera como resultado inicial')
        for step,(_,shown) in zip(steps,calls):
            content = json.loads(shown).get(step['nodo'])
            if not content or not step['pista'].strip() or not contains(content, step['pista']):
                raise ValueError('Pista no verificable en la respuesta anterior')
        queries = [json.loads(call[0]) for call in calls]
        if not args.sesion or any(query.get('sesion') != args.sesion for query in queries):
            raise ValueError('Las referencias deben pertenecer a la misma sesión del ensayo')
        capture = capture_bridge(steps, queries, declaration['senales'])
        footprint = dict(busquedas=queries, saltos=steps, captura=capture)
        db.execute('INSERT INTO lab_route(nombre,destino,huella) VALUES (?,?,?)',
                   (args.nombre,args.destino,json.dumps(footprint,ensure_ascii=False)))
    return dict(estado='guardada_en_observacion',ruta=args.nombre,destino=args.destino,
                captura=capture,saltos=steps)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest='mode', required=True)
    subs.add_parser('preparar')
    s = subs.add_parser('recordar')
    s.add_argument('query'); s.add_argument('--pregunta'); s.add_argument('--parafrasis', action='append', default=[])
    s.add_argument('--sustantivos', action='append', default=[]); s.add_argument('--sinonimos', action='append', default=[])
    s.add_argument('--rutas', action='store_true'); s.add_argument('--sesion')
    f = subs.add_parser('feedback')
    f.add_argument('nombre'); f.add_argument('destino'); f.add_argument('inicio', type=int); f.add_argument('saltos')
    f.add_argument('--si-era-ese', action='store_true'); f.add_argument('--sesion', required=True)
    args = p.parse_args()
    if args.mode == 'preparar':
        seed()
    elif not DB.is_file():
        p.error('Ejecuta preparar primero')
    else:
        print(json.dumps((search if args.mode == 'recordar' else feedback)(args),ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
