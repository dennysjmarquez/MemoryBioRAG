"""Operator-only correction routes for the configured local memory."""
import argparse
from contextlib import closing
import logging
import os
from pathlib import Path
import sqlite3
from uuid import uuid4

LOG = logging.getLogger(__name__)

SCOPE = 'local-cli'
FLAG = 'BIORAG_RUTAS_CORRECCION'


def enabled():
    return os.environ.get(FLAG, '1') == '1'


def main(argv=None):
    from core.cli_notes import help_intro, help_end
    parser = argparse.ArgumentParser(prog='biorag rutas', formatter_class=argparse.RawDescriptionHelpFormatter,
                                     description=help_intro('rutas', __doc__), epilog=help_end('rutas'))
    sub = parser.add_subparsers(dest='action', required=True)
    confirm = sub.add_parser('confirmar', help='Register an explicitly confirmed correction')
    confirm.add_argument('recuerdo')
    for field in ('fallo', 'exito', 'contexto'):
        confirm.add_argument('--' + field, required=True)
    listing = sub.add_parser('listar', help='List local route IDs and status')
    revoke = sub.add_parser('revocar', help='Revoke a local confirmation by ID')
    revoke.add_argument('id')
    for command in (confirm, listing, revoke):
        command.add_argument('--db', help='Existing prepared local SQLite file; defaults to the configured memory')
    args = parser.parse_args(argv)

    from core.database_access import connect, connect_readonly
    from core.memory.correction_routes import CorrectionStore, verify_route_schema, route_cues
    from core.paths import resolve_db_path
    from core.schema_status import check_schema_version

    path = Path(args.db if args.db is not None else resolve_db_path()).expanduser().resolve()
    try:
        if not path.is_file():
            raise ValueError('No existe la memoria local configurada.')
        opener = connect_readonly if args.action == 'listar' else connect
        with closing(opener(path)) as conn:
            check_schema_version(conn)
            verify_route_schema(conn)
            store = CorrectionStore(conn)
            if args.action == 'listar':
                for key, target, revoked in conn.execute('''SELECT confirmation,target,revoked FROM
                        correction_routes_v1 WHERE scope=? ORDER BY confirmation''', (SCOPE,)):
                    print(f'{key}\t{target}\t{"revocada" if revoked else "confirmada"}\t{SCOPE}')
                return 0
            with conn:
                conn.execute('BEGIN IMMEDIATE')
                if args.action == 'confirmar':
                    texts = (args.fallo, args.exito, args.contexto)
                    if any(len(text) > 1024 or not route_cues(text) for text in texts):
                        raise ValueError('Cada pista debe tener una palabra útil y hasta 1024 caracteres.')
                    if not route_cues(args.contexto) - (route_cues(args.fallo) | route_cues(args.exito)):
                        raise ValueError('Indica una pista de contexto que no repita las formulaciones.')
                    key = uuid4().hex
                    store.confirm(confirmation=key, scope=SCOPE, target=args.recuerdo,
                                  failed=args.fallo, successful=args.exito, context=args.contexto)
                    message = f'Confirmada: {key}'
                else:
                    if not store.revoke(confirmation=args.id, scope=SCOPE):
                        raise ValueError('No hay una confirmación activa con ese ID.')
                    message = f'Revocada: {args.id} (scope: {SCOPE})'
            print(message)
        return 0
    except (ValueError, OSError, RuntimeError, sqlite3.Error) as exc:
        parser.exit(2, f'biorag rutas: {exc}\n')


def local_suggestions(memory, text, context, base, category=None):
    suggestions, _ = local_suggestions_with_status(memory, text, context, base, category)
    return suggestions


def local_suggestions_with_status(memory, text, context, base, category=None):
    """Return (suggestions, read_failed) without exposing exception details."""
    from core.memory.correction_routes import CorrectionStore, verify_route_schema, route_cues

    if not route_cues(context[:1024]) - route_cues(text[:1024]):
        return [], False
    def read(conn):
        verify_route_schema(conn)
        already_shown = {row[0] for row in base}

        def authorize(node):
            if node in already_shown:
                return False
            if category is None:
                return True
            return conn.execute('SELECT 1 FROM largo_plazo WHERE concepto=? AND categoria=?',
                                (node, memory._resolver_categoria_id(category))).fetchone() is not None

        store = CorrectionStore(conn)
        return store.suggest(scope=SCOPE, snapshot=store.snapshot(scope=SCOPE, fail_closed=True),
                             query=dict(text=text, context=context), enabled=True,
                             authorize_node=authorize)
    try:
        if not memory.conn.in_transaction:
            return read(memory.conn), False
        # Search can leave unrelated writes uncommitted when logging is off.
        # Read only committed route evidence without committing caller writes.
        path = next((filename for _, name, filename in memory.conn.execute('PRAGMA database_list')
                     if name == 'main' and filename), None)
        if path is None:
            return [], False
        with closing(sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro',
                                     uri=True, timeout=0.05)) as reader:
            return read(reader), False
    except (ValueError, RuntimeError, sqlite3.Error) as exc:
        # Do not log paths, queries, or exception details.
        LOG.debug("Correction route supplement unavailable (%s)", type(exc).__name__)
        return [], True


def show_suggestions(memory, text, context, base, category=None, *, completo=False):
    suggestions = local_suggestions(memory, text, context, base, category)
    if not suggestions:
        return False
    print('\nSugerencias por correcciones confirmadas (fuera del ranking):')
    for item in suggestions:
        content = item['content'] if completo else item['content'][:240]
        print(f"  {item['target']}: {content}")
        for ev in item['evidence']:
            print(f"    {ev['confirmation']} · consulta: {', '.join(ev['query_words'])} · contexto: {', '.join(ev['context_words'])}")
    return True
