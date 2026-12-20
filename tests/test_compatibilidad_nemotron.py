import subprocess
import sys

import pytest

from scripts.experimentos import compatibilidad_nemotron as compat


@pytest.mark.parametrize('enabled', [True, False])
def test_disposable_home_preserves_only_enabled_python_user_site(tmp_path, monkeypatch, enabled):
    monkeypatch.setattr(compat.site, 'ENABLE_USER_SITE', enabled)
    user_base = tmp_path / 'python-packages'
    monkeypatch.setattr(compat.site, 'USER_BASE', str(user_base))
    monkeypatch.setenv('NVIDIA_API_KEY', 'synthetic-sentinel')
    monkeypatch.setenv('BIORAG_PATH', 'must-not-inherit')
    home = tmp_path / 'disposable'
    home.mkdir()
    env = compat._child_environment(str(home), home / 'control.db')
    assert env['HOME'] == str(home)
    assert env['BIORAG_PATH'] == str(home / 'control.db')
    assert 'NVIDIA_API_KEY' not in env
    if enabled:
        assert env['PYTHONUSERBASE'] == str(user_base)
        output = subprocess.check_output([sys.executable, '-c', 'import site; print(site.getuserbase())'], env=env, text=True)
        assert output.strip() == str(user_base)
    else:
        assert 'PYTHONUSERBASE' not in env
        assert env['PYTHONNOUSERSITE'] == '1'
