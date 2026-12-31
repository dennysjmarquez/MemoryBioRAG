"""Phase A integrated route cycle on an isolated copy of the canonical snapshot."""
import asyncio
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from mcp.shared.memory import create_connected_server_and_client_session

from core.local_routes_cli import main as routes_cli
from core.memory.correction_routes import CorrectionStore
from core.memory.route_confirmation_schema import ensure_route_confirmation_schema
from core.memory.route_confirmation_store import EpisodeInstance, RouteConfirmationStore
from core.mcp_server.route_verdict import build_dedicated_route_server


def _run_route_cycle(tmp_path, monkeypatch, capsys, *, expanded, source=None):
    from core.memory_service import reset_cerebro

    if source is None:
        source = Path(__file__).resolve().parents[1] / 'snapshots/qa_escape_qcr_20260811.db'
    database = tmp_path / ('expanded.db' if expanded else 'baseline.db')
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro&immutable=1', uri=True)) as src:
        with closing(sqlite3.connect(database)) as dst:
            src.backup(dst)
            ensure_route_confirmation_schema(dst)
            CorrectionStore(dst).install()
            before = dst.execute('SELECT count(*) FROM largo_plazo').fetchone()[0]
            if expanded:
                dst.executemany('''INSERT INTO largo_plazo
                    (concepto, contenido, categoria, estado, sustantivos_clave, creado_en)
                    VALUES (?, 'acuarela pentagrama orquídea', 1, 'activo', 'acuarela,orquídea', 1750000000)''',
                    [(f'fase_a_irrelevante_{i}',) for i in range(3)])
            dst.commit()
    monkeypatch.setenv('BIORAG_PATH', str(database))
    monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
    monkeypatch.setenv('BIORAG_NEURONA', '0')
    monkeypatch.setenv('BIORAG_NO_LOG', '1')
    reset_cerebro()
    with EpisodeInstance(database) as instance, closing(sqlite3.connect(database)) as db:
        scope = RouteConfirmationStore(db, instance=instance).open_episode(
            memory=CorrectionStore(db)._identity(), connection='phase-a')
        metrics = {}
        server = build_dedicated_route_server(database, scope=scope, instance=instance, metrics=metrics)

        async def call(client, name, args):
            result = await client.call_tool(name, args)
            assert not result.isError
            if name == 'confirmar_ruta':
                return result.structuredContent
            text = result.content[0].text
            return json.loads(text[text.index('{'):])

        async def scenario():
            async with create_connected_server_and_client_session(server) as client:
                nouns = 'dimensiones,servidor'
                first = await call(client, 'recordar', dict(query='quasarzz', sustantivos_clave=nouns))
                assert first['resultados'] == [] and 'candidatas_ruta' not in first
                disabled = await call(client, 'recordar', dict(query='dimensiones', sustantivos_clave=nouns, usar_correcciones=False))
                second = await call(client, 'recordar', dict(query='dimensiones', sustantivos_clave=nouns))
                candidate, = second['candidatas_ruta']
                target = candidate['concepto']
                assert target in [row['concepto'] for row in second['resultados'][:5]]
                assert (await call(client, 'confirmar_ruta', candidate['argumentos']['confirmar']))['estado'] == 'registrado'
                assert await call(client, 'contexto_fin', {'agente': 'fase-a'})
                lookup = dict(query='quasarzz inédito', sustantivos_clave=nouns, contexto_ruta='servidor')
                before = await call(client, 'recordar', lookup | {'usar_correcciones': False})
                after = await call(client, 'recordar', lookup)
                assert after['resultados'] == before['resultados']
                assert target in [row['concepto'] for row in after['sugerencias_confirmadas']]
                capsys.readouterr()
                monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
                assert routes_cli(['listar', '--db', str(database)]) == 0
                match, = [line.split('\t') for line in capsys.readouterr().out.splitlines()
                          if line.startswith('ruta-explicita-')]
                key, listed_target, status, route_scope = match
                assert (listed_target, status, route_scope) == (target, 'confirmada', 'local-cli')
                assert candidate['candidata_id'] not in key
                assert routes_cli(['revocar', key, '--db', str(database)]) == 0
                assert 'scope: local-cli' in capsys.readouterr().out
                monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
                assert (await call(client, 'consolidar', {}))['estado_rutas']['promoted'] == 0
                revoked = await call(client, 'recordar', lookup)
                assert revoked['resultados'] == before['resultados']
                assert target not in [row['concepto'] for row in revoked['sugerencias_confirmadas']]
                # Exercise both legacy contracts without learning another explicit route.
                peer = next(row['concepto'] for row in second['resultados'] if row['concepto'] != target)
                count = db.execute('SELECT count(*) FROM correction_routes_v1').fetchone()
                assert (await call(client, 'feedback', {'concepto': target, 'util': True}))['status'] == 'ok'
                assert (await call(client, 'vincular', {'a': target, 'b': peer}))['status'] == 'ok'
                assert db.execute('SELECT count(*) FROM sinapsis WHERE (origen=? AND destino=?) '
                                  'OR (origen=? AND destino=?)', (target, peer, peer, target)).fetchone() == (2,)
                assert db.execute('SELECT count(*) FROM correction_routes_v1').fetchone() == count
                assert metrics == {'skipped_concurrent': 0, 'error_procesamiento_rutas': 0}
                comparable = {key: candidate[key] for key in ('concepto', 'consulta_original', 'reformulacion')}
                return first['resultados'], second['resultados'][:5], comparable, before['resultados'], match[2:], disabled['resultados'][:5]


        try:
            return before, asyncio.run(scenario())
        finally:
            reset_cerebro()


def test_route_cycle_from_real_search_through_revocation(tmp_path, monkeypatch, capsys):
    _run_route_cycle(tmp_path, monkeypatch, capsys, expanded=False)


def test_prepared_reference_survives_irrelevant_growth(tmp_path, monkeypatch, capsys):
    from core.memory.growth_stable_fts import REFERENCE_FTS
    from core.memory_store import SQLiteMemoryBioRAG

    snapshot = Path(__file__).resolve().parents[1] / 'snapshots/qa_escape_qcr_20260811.db'
    prepared = tmp_path / 'prepared.db'
    with closing(sqlite3.connect(snapshot.as_uri() + '?mode=ro&immutable=1', uri=True)) as src:
        with closing(sqlite3.connect(prepared)) as dst:
            src.backup(dst)
    SQLiteMemoryBioRAG(str(prepared)).cerrar_sistema()
    n_base, baseline = _run_route_cycle(tmp_path, monkeypatch, capsys, expanded=False, source=prepared)
    n_expanded, expanded = _run_route_cycle(tmp_path, monkeypatch, capsys, expanded=True, source=prepared)
    assert n_base == n_expanded
    totals = []
    for filename in ('baseline.db', 'expanded.db'):
        with closing(sqlite3.connect(tmp_path / filename)) as db:
            assert db.execute(f'SELECT count(*) FROM {REFERENCE_FTS}').fetchone() == (n_base,)
            totals.append(db.execute('SELECT count(*) FROM largo_plazo').fetchone()[0])
    assert totals[1] - totals[0] == 3  # contexto_fin can add the same session summary in both runs.
    assert expanded == baseline
