import hashlib
import json
import sqlite3
import subprocess
import sys
from contextlib import closing

import pytest

from core.schema_status import CURRENT_SCHEMA_VERSION
from scripts.experimentos import piloto_humano_copia as pilot
from scripts.experimentos.compatibilidad_nemotron import _child_environment
from scripts.experimentos.conductor_super_vl import CONTROL
from scripts.experimentos.control_host_rutas import FIRST, SECOND, HINT
from scripts.experimentos.diario_piloto_humano import WEEK, open_journal


def seal(root):
    (root / 'copia.sqlite').chmod(0o600)
    digest = hashlib.sha256((root / 'copia.sqlite').read_bytes()).hexdigest()
    marker = root / 'copia.sha256'
    marker.write_text(f'{digest}  copia.sqlite\n')
    marker.chmod(0o600)
    return digest


@pytest.fixture
def staged(tmp_path):
    root = tmp_path / 'private'
    root.mkdir(mode=0o700)
    source = root / 'copia.sqlite'
    subprocess.run([sys.executable, str(CONTROL), 'fixture', str(source)], cwd=root,
                   env=_child_environment(str(root), source), capture_output=True, check=True, timeout=40)
    with closing(sqlite3.connect(source)) as conn, conn:
        conn.execute(f'PRAGMA user_version={CURRENT_SCHEMA_VERSION}')
    seal(root)
    return root


def invoke(root, mode, answers=()):
    values = iter(answers)

    def read(prompt):
        try:
            return next(values)
        except StopIteration:
            raise EOFError from None

    return pilot.operate(root, mode, read=read, display=lambda _: None)


def test_isolated_manual_mcp_then_persistent_correction(staged, monkeypatch):
    original = (staged / 'copia.sqlite').read_bytes()
    counts = pilot._counts
    sampled = []

    def observe(path):
        result = counts(path)
        sampled.append(result)
        return result

    monkeypatch.setattr(pilot, '_counts', observe)
    result = invoke(staged, 'run', (FIRST, HINT, SECOND, '1', 's', '0'))
    assert result['completed'] == 1 and result['would_use'] == 1
    assert sampled == [(0, 0), (0, 0)]
    assert (result['audited_sessions'], result['native_verdicts'], result['promotions']) == (1, 0, 0)
    assert (staged / 'copia.sqlite').read_bytes() == original
    journal = staged / 'diario.jsonl'
    assert journal.stat().st_mode & 0o777 == 0o600
    assert FIRST not in json.dumps(result)
    assert invoke(staged, 'review', ('1',))['corrections'] == 1
    assert invoke(staged, 'run')['status'] == 'stopped'


@pytest.mark.parametrize('change', ['content', 'scope', 'delete', 'replace'])
def test_incomplete_and_stale_across_processes(staged, change):
    original = pilot._original(staged / 'copia.sqlite', SECOND)
    with open_journal(staged / 'diario.jsonl') as j:
        j.append('start', at=1)
        ident = j.shown(SECOND, original[1], FIRST, SECOND)
        j.append('decision', review=ident, value='would_use')
        assert j.state(now=1 + WEEK)['status'] == 'inconclusive'
    with closing(sqlite3.connect(staged / 'copia.sqlite')) as conn, conn:
        sql = {'content': 'UPDATE largo_plazo SET contenido=contenido || ? WHERE concepto=?',
               'scope': 'UPDATE largo_plazo SET categoria=? WHERE concepto=?',
               'delete': 'DELETE FROM largo_plazo WHERE concepto=?',
               'replace': 'UPDATE largo_plazo SET creado_en=? WHERE concepto=?'}[change]
        args = {'content': (' distinto', SECOND), 'scope': (2, SECOND), 'delete': (SECOND,),
                'replace': ('2026-01-01 01:00:00', SECOND)}[change]
        conn.execute(sql, args)
    seal(staged)
    report = invoke(staged, 'summary')
    assert report['incomplete'] == report['stale'] == 1 and report['completed'] == 0


def test_rejects_alias_sidecars_and_changed_seal_before_sqlite(staged, tmp_path, monkeypatch):
    source = staged / 'copia.sqlite'
    other = tmp_path / 'untouched.db'
    source.rename(other)
    source.symlink_to(other)
    def forbidden(*args, **kwargs):
        pytest.fail('must reject without opening any SQLite database')
    monkeypatch.setattr(pilot.sqlite3, 'connect', forbidden)
    with pytest.raises(OSError):
        pilot.verified_snapshot(staged, tmp_path / 'scratch1')
    source.unlink()
    source.hardlink_to(other)
    with pytest.raises(ValueError):
        pilot.verified_snapshot(staged, tmp_path / 'scratch2')
    source.unlink()
    other.rename(source)
    sidecar = staged / 'copia.sqlite-wal'
    sidecar.touch()
    with pytest.raises(ValueError):
        pilot.verified_snapshot(staged, tmp_path / 'scratch3')
    sidecar.unlink()
    with source.open('ab') as file:
        file.write(b'x')
    with pytest.raises(ValueError):
        pilot.verified_snapshot(staged, tmp_path / 'scratch4')


def test_cap_and_primary_threshold(tmp_path):
    with open_journal(tmp_path / 'diario.jsonl') as j:
        j.append('start', at=10)
        for i in range(5):
            ident = j.shown('target', 'stamp', 'q', 'r')
            j.append('decision', review=ident, value='no_decision')
            j.append('complete', review=ident, useful='yes' if i < 3 else 'no', interruption=2 if i == 4 else 0)
        assert j.state(now=11)['status'] == 'threshold_met'
        with pytest.raises(ValueError):
            j.shown('target', 'stamp', 'q', 'r')


def test_unverified_close_is_not_resumed(staged):
    with open_journal(staged / 'diario.jsonl') as journal:
        journal.append('start', at=1)
        journal.append('session_start')
    assert invoke(staged, 'run')['status'] == 'inconclusive_unverified_close'
