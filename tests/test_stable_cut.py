import hashlib
from pathlib import Path
import subprocess

import pytest


@pytest.fixture
def cut(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    import stable_cut
    return stable_cut


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def test_cut_uses_committed_bytes_without_switching_or_cleaning_checkout(tmp_path, cut):
    git(tmp_path, 'init', '-q')
    (tmp_path / 'VERSION').write_text('v1.2\n')
    (tmp_path / 'module.py').write_text('original\n')
    git(tmp_path, 'add', '--', 'VERSION', 'module.py')
    git(tmp_path, '-c', 'user.name=QA', '-c', 'user.email=qa@example.invalid', 'commit', '-qm', 'base')
    git(tmp_path, 'tag', 'v1.2')
    commit = git(tmp_path, 'rev-parse', 'HEAD').decode().strip()
    (tmp_path / 'module.py').write_text('dirty\n')
    (tmp_path / 'local.txt').write_text('untracked\n')
    before = git(tmp_path, 'status', '--porcelain')
    with cut.committed_tree(tmp_path, commit) as (tree, actual, tracked):
        assert actual == commit and tracked == {'VERSION', 'module.py'}
        assert (tree / 'module.py').read_text() == 'original\n'
        assert not (tree / 'local.txt').exists()
    assert git(tmp_path, 'status', '--porcelain') == before
    base = cut.baseline(tmp_path, 'v1.2')
    assert base['commit'] == commit
    assert cut.product_delta(base['files'], [dict(path='module.py', sha256=hashlib.sha256(b'new').hexdigest()),
                                            dict(path='new', sha256='new')]) == dict(
        added=['new'], removed=['VERSION'], changed=['module.py'])
    with pytest.raises(cut.PackagingError):
        cut.baseline(tmp_path, 'v1.1')
