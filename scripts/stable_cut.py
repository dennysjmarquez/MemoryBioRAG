"""Local, read-only Git snapshots and product-tree comparisons for Stable cuts."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from contextlib import contextmanager

from stable_packaging import PackagingError, _normalized_relative, _tree_inventory


def git(repo, *args):
    try:
        return subprocess.run(['git', '--no-replace-objects', '-C', str(repo), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise PackagingError(f'Git snapshot command failed: {args[0]}.') from exc


@contextmanager
def committed_tree(repo: Path, ref: str):
    """Materialize exact blobs without checking out or changing a ref or index."""
    commit = git(repo, 'rev-parse', '--verify', '--end-of-options', ref + '^{commit}').decode().strip()
    algorithm = 'sha1' if len(commit) == 40 else 'sha256'
    if not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', commit):
        raise PackagingError('Invalid immutable Git commit ID.')
    entries = {}
    for record in git(repo, 'ls-tree', '-rz', commit).split(b'\0'):
        if not record:
            continue
        header, name = record.split(b'\t', 1)
        mode, kind, oid = header.decode().split()
        if kind != 'blob':
            raise PackagingError('Submodules are not supported in committed Stable cuts.')
        entries[_normalized_relative(name.decode())] = (mode, oid)
    with tempfile.TemporaryDirectory(prefix='biorag-stable-cut-') as folder, tempfile.TemporaryFile() as archive:
        root = Path(folder)
        try:
            subprocess.run(['git', '--no-replace-objects', '-C', str(repo), 'archive', '--format=tar', commit],
                           stdout=archive, stderr=subprocess.PIPE, check=True)
            archive.seek(0)
            seen = set()
            links = []
            with tarfile.open(fileobj=archive, mode='r:') as tar:
                for item in tar:
                    name = _normalized_relative(item.name.rstrip('/'))
                    if item.isdir():
                        continue
                    if name not in entries or name in seen:
                        raise PackagingError('Unexpected path in Git archive.')
                    mode, oid = entries[name]
                    dest = root / name
                    if item.issym() and mode == '120000':
                        data = item.linkname.encode()
                        links.append(dest)
                    elif item.isfile() and mode in {'100644', '100755'}:
                        data = tar.extractfile(item).read()
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(data)
                        dest.chmod(0o755 if mode == '100755' else 0o644)
                    else:
                        raise PackagingError('Unexpected entry type in Git archive.')
                    header = f'blob {len(data)}\0'.encode()
                    if hashlib.new(algorithm, header + data).hexdigest() != oid:
                        raise PackagingError(f'Git archive transformed a committed blob: {name}')
                    seen.add(name)
            if seen != entries.keys():
                raise PackagingError('Git archive omitted committed files (check export-ignore).')
            # Never materialize the real target. The existing source auditor
            # excludes or blocks symbolic links; no outside file is accessed.
            for dest in links:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.symlink_to('.stable-cut-symlink-not-followed')
        except (OSError, UnicodeError, subprocess.CalledProcessError, tarfile.TarError) as exc:
            raise PackagingError('Could not materialize verified Git tree.') from exc
        yield root, commit, seen


def product_delta(base, candidate):
    def index(rows):
        return {row['path']: row['sha256'] for row in rows}

    old, new = index(base), index(candidate)
    return dict(added=sorted(new.keys() - old.keys()), removed=sorted(old.keys() - new.keys()),
                changed=sorted(k for k in old.keys() & new.keys() if old[k] != new[k]))


def baseline(repo, tag):
    with committed_tree(repo, 'refs/tags/' + tag) as (tree, commit, _):
        version = tree / 'VERSION'
        if (not version.is_file() or version.is_symlink()
                or version.read_text().strip() != tag or any(p.is_symlink() for p in tree.rglob('*'))):
            raise PackagingError('Baseline tag does not identify an expected regular-file Stable tree.')
        return dict(tag=tag, commit=commit, files=_tree_inventory(tree))
