from types import SimpleNamespace

from scripts.experimentos import lanzar_serie_super_vl as launch


def test_key_and_written_confirmation_are_required_before_provider(tmp_path, monkeypatch):
    args = SimpleNamespace(schedule=tmp_path / 'schedule', log_dir=tmp_path / 'logs')
    monkeypatch.setattr(launch, '_inputs', lambda _: ('a' * 64, {}))

    def forbidden(*args, **kwargs):
        raise AssertionError('provider or confirmation was touched')

    assert launch.launch(args, key=None, read_confirmation=forbidden, make_provider=forbidden) == {
        'status': 'missing_local_key', 'api_requests': 0,
    }
    assert launch.launch(args, key='synthetic', read_confirmation=lambda: 'sí', make_provider=forbidden) == {
        'status': 'not_authorized', 'api_requests': 0,
    }
    assert not list(tmp_path.iterdir())


def test_interrupted_run_never_automatically_resumes_or_records_credential(tmp_path, monkeypatch):
    args = SimpleNamespace(reference=tmp_path / 'reference', schedule=tmp_path / 'schedule',
                           log_dir=tmp_path / 'logs')
    monkeypatch.setattr(launch, '_inputs', lambda _: ('b' * 64, {}))
    monkeypatch.setattr(launch, 'preflight', lambda _: None)
    launched = []

    def simulate(**kwargs):
        launched.append(True)
        raise KeyboardInterrupt

    monkeypatch.setattr(launch.runner, 'run_series', simulate)
    call = dict(key='synthetic-secret-sentinel', read_confirmation=lambda: launch.CONFIRMATION,
                make_provider=lambda key: object())
    assert launch.launch(args, **call)['status'] == 'interrupted_do_not_resume'
    args.log_dir = tmp_path / 'another-log-dir'
    assert launch.launch(args, **call)['status'] == 'already_started_or_log_exists'
    assert len(launched) == 1
    assert all(b'synthetic-secret-sentinel' not in p.read_bytes() for p in tmp_path.iterdir())


def test_invalid_mcp_frame_leaves_no_attempt_marker(tmp_path, monkeypatch):
    args = SimpleNamespace(reference=tmp_path / 'ref', schedule=tmp_path / 'schedule',
                           log_dir=tmp_path / 'logs')
    monkeypatch.setattr(launch, '_inputs', lambda _: ('c' * 64, {}))

    def fail(reference):
        raise ValueError('Invalid MCP frame')

    providers = []
    monkeypatch.setattr(launch, 'preflight', fail)
    result = launch.launch(args, key='synthetic', read_confirmation=lambda: launch.CONFIRMATION,
                           make_provider=lambda key: providers.append(key))
    assert result == {'status': 'mcp_preflight_failed', 'api_requests': 0, 'error_type': 'ValueError'}
    assert not providers and not list(tmp_path.iterdir())
