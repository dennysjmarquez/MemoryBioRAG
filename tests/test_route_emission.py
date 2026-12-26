import json
import sqlite3
from contextlib import closing
from statistics import median
from time import perf_counter

from core.mcp_server.route_emission import ERROR, WARNING, RouteEmission, add_emission
from core.memory.route_confirmation_schema import TABLE, ensure_route_confirmation_schema
from core.memory.route_confirmation_store import EpisodeInstance, RouteConfirmationStore


def test_emission_transport_and_writer_contention(tmp_path):
    file = tmp_path / 'synthetic.db'
    target = 'Destino {sintético}'
    with closing(sqlite3.connect(file)) as reader, closing(sqlite3.connect(file)) as blocker:
        ensure_route_confirmation_schema(reader)
        reader.execute('CREATE TABLE correction_routes_identity_v1 (singleton, token)')
        reader.execute("INSERT INTO correction_routes_identity_v1 VALUES (1, 'memory')")
        reader.execute('CREATE TABLE largo_plazo (id, creado_en, categoria, contenido, concepto, estado)')
        reader.execute("INSERT INTO largo_plazo VALUES (1, 0, 'c', 'privado', ?, 'activo')", (target,))
        reader.commit()
        instance = EpisodeInstance()
        store = RouteConfirmationStore(reader, instance=instance)
        scope = store.open_episode(memory='memory', connection='dedicated')
        base = {'total': 1, 'resultados': [{'concepto': target}], 'sugerencias_confirmadas': []}

        def attempt(locked, current_scope=scope):
            emitter = RouteEmission(file, scope=current_scope, instance=instance)
            assert emitter(reader, 'primera consulta', 'dominio común', []) == []
            payload, warnings = base.copy(), ['aviso temporal', 'aviso de brecha']
            if locked:
                blocker.execute('BEGIN IMMEDIATE')
            try:
                start = perf_counter()
                add_emission(payload, warnings, emitter, reader, 'segunda búsqueda', 'dominio común', [target])
                elapsed = perf_counter() - start
            finally:
                if locked:
                    blocker.rollback()
            return payload, warnings, elapsed

        payload, warnings, blocked = attempt(True)
        assert payload == base
        assert warnings == ['aviso temporal', 'aviso de brecha', ERROR]
        assert reader.execute(f'SELECT count(*) FROM {TABLE}').fetchone() == (0,)
        assert .015 <= blocked < .5
        payload, warnings, released = attempt(False)
        samples = {'blocked': [blocked], 'released': [released]}
        for _ in range(9):
            trial_scope = store.open_episode(memory='memory', connection='dedicated')
            response, notices, duration = attempt(True, trial_scope)
            assert response == base and notices[-1] == ERROR
            assert reader.execute(f'SELECT count(*) FROM {TABLE} WHERE episode_id=?',
                                  (trial_scope.episode,)).fetchone() == (0,)
            samples['blocked'].append(duration)
            response, notices, duration = attempt(False, trial_scope)
            assert 'candidatas_ruta' in response and notices[-1] == WARNING
            samples['released'].append(duration)
        for label, times in samples.items():
            print(f'{label} n={len(times)} min/median/max ms: '
                  f'{min(times)*1000:.2f}/{median(times)*1000:.2f}/{max(times)*1000:.2f}')
        assert warnings[-1] == WARNING
        response = '\n'.join(warnings) + '\n\n' + json.dumps(payload, ensure_ascii=False)
        assert json.loads(response[response.index('{'):]) == payload
        candidate, = payload.pop('candidatas_ruta')
        assert payload == base
        assert candidate['concepto'] == target and 'privado' not in response
        assert set(candidate['argumentos']) == {'confirmar', 'descartar'}
        assert reader.execute(f'SELECT candidate_id FROM {TABLE} WHERE episode_id=?', (scope.episode,)).fetchone() == (candidate['candidata_id'],)
        assert attempt(False)[0] == base  # duplicate: no new candidate or warning


def test_emission_error_has_no_private_details():
    def broken():
        raise sqlite3.DatabaseError('details never shown')

    payload, warnings = {'resultados': []}, ['original']
    add_emission(payload, warnings, broken)
    assert payload == {'resultados': []}
    assert warnings == ['original', ERROR]


def test_recordar_tool_opt_out_and_auxiliary_failure(tmp_path, monkeypatch):
    import asyncio
    from mcp.server.fastmcp import FastMCP
    from core.memory_service import reset_cerebro
    from core.memory_store import SQLiteMemoryBioRAG
    from core.mcp_server.search import register

    path = str(tmp_path / 'tool.db')
    monkeypatch.setenv('BIORAG_PATH', path)
    SQLiteMemoryBioRAG(path).cerrar_sistema()
    calls = []

    def fail(*args):
        calls.append(True)
        raise sqlite3.OperationalError('private')

    def server(emitter):
        mcp = FastMCP('test')
        register(mcp, local_stdio=True, route_emission=emitter)
        return mcp

    plain, preview = server(None), server(fail)
    assert [t.name for t in asyncio.run(plain.list_tools())] == [
        t.name for t in asyncio.run(preview.list_tools())]
    assert 'confirmar_ruta' not in [t.name for t in asyncio.run(preview.list_tools())]

    def run(mcp):
        reset_cerebro()
        result = asyncio.run(mcp.call_tool('recordar', {'query': 'consulta', 'sustantivos_clave': 'dominio'}))
        return result[0][0].text

    try:
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
        assert run(preview) == run(plain)
        assert not calls
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
        before, after = run(plain), run(preview)
        assert calls == [True]
        assert after.replace('\n' + ERROR, '', 1) == before
        assert 'private' not in after
    finally:
        reset_cerebro()


def test_no_matching_candidate_and_concurrent_observation_are_quiet(tmp_path):
    from types import SimpleNamespace

    path = tmp_path / 'quiet.db'
    with closing(sqlite3.connect(path)) as db:
        db.execute('CREATE TABLE correction_routes_identity_v1 (singleton, token)')
        db.execute("INSERT INTO correction_routes_identity_v1 VALUES (1, 'memory')")
        instance = EpisodeInstance()
        from core.memory.route_candidate_policy import CandidateScope
        scope = CandidateScope('memory', 'connection', instance.new_episode_id())
        emitter = RouteEmission(path, instance=instance, scope=scope)
        emitter.observations = SimpleNamespace(observe=lambda *args, **kwargs: None,
            pending={scope.episode: SimpleNamespace(candidates={'not-shown': 'stamp'})})
        payload, warnings = {}, []
        add_emission(payload, warnings, emitter, db, 'consulta', 'dominio', ['other'])
        with emitter.lock:
            add_emission(payload, warnings, emitter, db, 'consulta', 'dominio', ['other'])
        assert payload == {} and warnings == []
        assert emitter.skipped_concurrent == 1


def test_pilot_arms_change_only_candidate_notice():
    from core.mcp_server.route_emission import VERDICT_CAUTION, VERDICT_WARNING

    candidate = [{'candidata_id': 'a' * 32, 'concepto': 'fixture'}]
    responses = []
    for show_notice in (True, False):
        payload, warnings = {'resultados': []}, ['aviso previo']
        add_emission(payload, warnings, lambda: candidate, verdict_preview=True, emit_warning=show_notice)
        responses.append((json.dumps(payload, ensure_ascii=False), warnings))
    assert responses[0][0] == responses[1][0]
    assert json.loads(responses[1][0])['candidatas_ruta'][0]['instruccion'] == VERDICT_CAUTION
    assert responses[0][1] == [*responses[1][1], VERDICT_WARNING]
    assert responses[1][1] == ['aviso previo']

    def fail():
        raise sqlite3.OperationalError('private')

    for show_notice in (True, False):
        payload, warnings = {}, []
        add_emission(payload, warnings, fail, emit_warning=show_notice)
        assert payload == {} and warnings == [ERROR]
