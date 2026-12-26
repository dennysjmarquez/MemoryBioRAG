#!/usr/bin/env python3
"""Launch one experimental MCP episode on a fresh copy of the bundled QA snapshot."""
import argparse
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / 'snapshots/qa_escape_qcr_20260811.db'
SNAPSHOT_SHA256 = '104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796'
METRICS = ('skipped_concurrent', 'error_procesamiento_rutas')


def verified_copy(destination):
    """Copy and authenticate the bundled bytes before opening them as SQLite."""
    if SNAPSHOT.is_symlink() or not SNAPSHOT.is_file():
        raise ValueError('Bundled QA snapshot unavailable')
    digest = hashlib.sha256()
    with SNAPSHOT.open('rb') as source, destination.open('xb') as target:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
            target.write(chunk)
    if digest.hexdigest() != SNAPSHOT_SHA256:
        raise ValueError('Bundled QA snapshot fingerprint mismatch')
    with closing(sqlite3.connect(destination.as_uri() + '?mode=ro', uri=True)) as db:
        if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise ValueError('Bundled QA snapshot failed integrity check')


@contextmanager
def private_transport():
    """Reserve stdout for MCP and report only aggregates on original stderr."""
    sys.stdout.flush()
    sys.stderr.flush()
    with os.fdopen(os.dup(1), 'w', encoding='utf-8') as protocol, \
            os.fdopen(os.dup(2), 'w', encoding='utf-8') as report, open(os.devnull, 'w') as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        yield protocol, report


def run_trial(workspace, protocol, metrics, *, emit_warning):
    database = workspace / 'memory.db'
    verified_copy(database)
    # Do not inherit paths, delegated database leases or telemetry settings.
    for name in tuple(os.environ):
        if name.startswith(('BIORAG_', 'XDG_')):
            del os.environ[name]
    os.environ.update(HOME=str(workspace), BIORAG_PATH=str(database),
                      BIORAG_DMN_ESTADO_PATH=str(workspace / 'dmn.json'),
                      BIORAG_BACKUPS_DIR=str(workspace / 'backups'),
                      BIORAG_RUTAS_CORRECCION='1', BIORAG_NO_LOG='1',
                      BIORAG_NLTK_AUTO_DOWNLOAD='0')
    os.chdir(workspace)
    sys.path.insert(0, str(ROOT))

    import anyio
    from mcp.server.stdio import stdio_server
    from core.memory.correction_routes import CorrectionStore
    from core.memory.route_confirmation_store import EpisodeInstance, RouteConfirmationStore
    from core.memory_service import reset_cerebro
    from core.memory_store import SQLiteMemoryBioRAG
    from core.mcp_server.route_verdict import build_dedicated_route_server

    SQLiteMemoryBioRAG(str(database)).cerrar_sistema()
    with EpisodeInstance(database) as instance:
        with closing(sqlite3.connect(database)) as db:
            routes = CorrectionStore(db)
            routes.install()
            db.commit()
            scope = RouteConfirmationStore(db, instance=instance).open_episode(
                memory=routes._identity(), connection=uuid4().hex)
        server = build_dedicated_route_server(database, scope=scope, instance=instance,
                                              metrics=metrics, emit_route_warning=emit_warning)

        async def serve():
            # FastMCP 1.30.0: supply a dedicated stream rather than its default sys.stdout.
            async with stdio_server(stdout=anyio.wrap_file(protocol)) as (reader, writer):
                await server._mcp_server.run(reader, writer, server._mcp_server.create_initialization_options())

        try:
            anyio.run(serve)
        finally:
            reset_cerebro()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--arm', choices=('notice', 'json-only'), required=True)
    options = parser.parse_args(argv)
    if os.name != 'posix':
        parser.exit(2, 'The experimental runner requires POSIX.\n')
    metrics = dict.fromkeys(METRICS, 0)
    status = 'ok'
    with private_transport() as (protocol, report):
        try:
            with TemporaryDirectory(prefix='biorag-route-trial-') as directory:
                run_trial(Path(directory).resolve(), protocol, metrics, emit_warning=options.arm == 'notice')
        except Exception:
            status = 'runner_error'
        print(json.dumps({'status': status, **{key: metrics[key] for key in METRICS}}), file=report, flush=True)
    return 0 if status == 'ok' else 1


if __name__ == '__main__':
    raise SystemExit(main())
