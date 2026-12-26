"""Synthetic round trips on isolated restored copies and the ordinary stdio catalog."""
from contextlib import closing
import json
import os
import sqlite3
import subprocess
import sys

import pytest

from core.memory.correction_routes import CorrectionStore
from core.route_pilot_copy import DB_NAME, prepare, review
from scripts.experimentos.compatibilidad_nemotron import _child_environment
from scripts.experimentos.conductor_super_vl import CONTROL
from scripts.experimentos.control_host_rutas import FIRST, HINT, SECOND
from tests.test_normal_mcp_route_detection import CHILD, _payload, _request

pytestmark = pytest.mark.skipif(os.name != 'posix', reason='POSIX stdio fixture')


def _round_trip(directory, mode):
    db = directory / DB_NAME
    env = _child_environment(str(directory), db)
    env.update(BIORAG_RUTAS_MODO=mode, BIORAG_RUTAS_PERMITIR_PROMOCION_EN_COPIA='1')
    from selectors import DefaultSelector, EVENT_READ

    with subprocess.Popen([sys.executable, '-c', CHILD], cwd=directory, env=env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0) as proc:
        count = 0

        def call(method, params, *, notification=False):
            nonlocal count
            count += 1
            proc.stdin.write(_request(method, params, None if notification else count))
            proc.stdin.flush()
            if notification:
                return None
            for _ in range(20):
                with DefaultSelector() as selector:
                    selector.register(proc.stdout, EVENT_READ)
                    assert selector.select(40)
                raw = proc.stdout.readline()
                message = json.loads(raw)
                if 'id' in message:
                    assert message['id'] == count
                    return raw
            pytest.fail('Unexpected notifications')

        def tool(name, **args):
            return call('tools/call', dict(name=name, arguments=args))

        def structured(name, **args):
            result = json.loads(tool(name, **args))['result']
            assert not result.get('isError'), result
            return result['structuredContent']

        try:
            call('initialize', dict(protocolVersion='2024-11-05', capabilities={},
                                   clientInfo=dict(name='test', version='1')))
            call('notifications/initialized', {}, notification=True)
            inventory = {t['name'] for t in json.loads(call('tools/list', {}))['result']['tools']}
            assert 'confirmar_ruta' in inventory and 'export_full' not in inventory
            assert 'candidatas_ruta' not in _payload(tool('recordar', query=FIRST, sustantivos_clave=HINT))
            candidate, = _payload(tool('recordar', query=SECOND, sustantivos_clave=HINT))['candidatas_ruta']
            ident = candidate['candidata_id']
            args = dict(candidata_id=ident, veredicto='confirmar', frase_persona='Sí, ese era.')
            assert structured('confirmar_ruta', **args)['estado'] == 'registrado'
            assert structured('confirmar_ruta', **args)['estado'] == 'ya_registrado'
            assert structured('confirmar_ruta', **{**args, 'frase_persona': 'Otra frase'})['estado'] == 'conflicto'
            assert structured('estado_candidata_ruta', candidata_id=ident)['estado'] == 'no_disponible'
            close = _payload(tool('sueno'))
            if mode == 'promocion':
                assert close['estado_rutas'] == {'candidata_id': ident, 'estado': 'promovida'}
                assert structured('estado_candidata_ruta', candidata_id=ident)['estado'] == 'promovida'
                later = _payload(tool('recordar', query=FIRST, sustantivos_clave=HINT, limite=5))
                assert SECOND not in {row['concepto'] for row in later['resultados']}
                assert later['sugerencias_confirmadas'][0]['concepto'] == SECOND
            else:
                assert 'estado_rutas' not in close
            proc.stdin.close()
            assert proc.wait(timeout=30) == 0
            return ident
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)


@pytest.mark.parametrize('mode', ['sombra', 'promocion'])
def test_copy_restore_and_pilot(mode, tmp_path):
    source = tmp_path / 'backup.db'
    subprocess.run([sys.executable, str(CONTROL), 'fixture', str(source)], cwd=tmp_path,
                   env=_child_environment(str(tmp_path), source), capture_output=True, check=True, timeout=40)
    with closing(sqlite3.connect(source)) as conn, conn:
        CorrectionStore(conn).install()
    original = source.read_bytes()
    directory = tmp_path / 'private'
    assert prepare(source, directory) == dict(status='ready', restore_tested=True)
    ident = _round_trip(directory, mode)
    row, = review(directory, 'listar')
    assert row['id'] == ident and row['frase'] == 'Sí, ese era.'
    if mode == 'promocion':
        assert row['estado'] == 'promovida' and row['entregas'] == 1 and not row['revocada']
        assert review(directory, 'revocar', ident, incorrect=True) == {'status': 'revoked'}
        assert review(directory, 'listar')[0]['revocada'] == 1
    else:
        assert row['estado'] == 'sombra' and row['objetivo'] is None and row['entregas'] == 0
    assert source.read_bytes() == original
