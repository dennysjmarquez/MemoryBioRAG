"""Instance lifetime proof for a local SQLite database; no time-based takeover."""
import os
from pathlib import Path
import re
import stat

from core.database_access import _windows_lock


def database_path(conn):
    main = next((row[2] for row in conn.execute('PRAGMA database_list') if row[1] == 'main'), '')
    return Path(main).resolve() if main else None


def _path(database, owner):
    if re.fullmatch(r'[0-9a-f]{32}', owner) is None:
        raise ValueError('Invalid episode lock owner')
    return database.with_name(f'{database.name}.route-owners') / owner


def _lock(path, *, create):
    mode = os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0)
    if create:
        path.parent.mkdir(mode=0o700, exist_ok=True)
        mode |= os.O_CREAT | os.O_EXCL
    fd = os.open(path, mode, 0o600)
    handle = os.fdopen(fd, 'r+b', buffering=0)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError('Episode owner lock is not a regular file')
        if os.name == 'posix':
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            overlap = None
        elif os.name == 'nt':
            overlap = _windows_lock(handle, exclusive=True)
        else:
            raise OSError('No supported episode lock backend')
        if not os.path.samestat(os.fstat(fd), path.stat(follow_symlinks=False)):
            raise OSError('Episode owner lock was replaced')
        if create:
            handle.write(path.name.encode('ascii'))
        elif handle.read(32) != path.name.encode('ascii'):
            raise OSError('Episode owner lock has no matching identity')
        return handle, overlap
    except BaseException:
        handle.close()
        raise


def acquire_owner(database, owner):
    return _lock(_path(database, owner), create=True)


def try_acquire_orphan(database, owner):
    """Never create a missing proof file; any unverified condition fails closed."""
    try:
        return _lock(_path(database, owner), create=False)
    except (OSError, ValueError):
        return None
