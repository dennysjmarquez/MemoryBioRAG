"""Owner-side provisioning for a disposable routes copy; never an updater."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import time

from core.database_backup import logical_fingerprint, rehearse_restore, verify_database

DB_NAME = 'rutas-piloto.db'
MARKER = 'rutas-piloto.json'
WEEK = 7 * 86400


def _private(path, mode, *, directory=False):
    info = path.lstat()
    valid = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if (not valid or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != mode or path.resolve() != path):
        raise ValueError('Ruta de piloto no privada o enlazada')
    return info


def verify_copy(database):
    path = Path(database).absolute()
    _private(path.parent, 0o700, directory=True)
    if path.name != DB_NAME or any((p / '.git').exists() for p in path.parents):
        raise ValueError('Se requiere la copia dedicada del piloto, fuera del repositorio')
    info = _private(path, 0o600)
    marker = path.parent / MARKER
    _private(marker, 0o600)
    record = json.loads(marker.read_text(encoding='utf-8'))
    if (record['dev'], record['ino']) != (info.st_dev, info.st_ino) or not record['restore_tested']:
        raise ValueError('Identidad de la copia no verificada')
    return path, record['created']


def prepare(backup, directory):
    backup, directory = Path(backup).absolute(), Path(directory).absolute()
    if (backup.resolve() != backup or not backup.is_file() or backup.name == DB_NAME
            or any(os.path.lexists(str(backup) + x) for x in ('-wal', '-shm', '-journal'))):
        raise ValueError('Usa un respaldo consistente sin enlaces ni archivos auxiliares')
    from core.paths import resolve_db_path, user_db_path, legacy_db_path

    if any(Path(name).exists() and backup.samefile(name)
           for name in (resolve_db_path(), user_db_path(), legacy_db_path())):
        raise ValueError('El respaldo no debe ser la base activa')
    if directory.parent.resolve() != directory.parent or any((p / '.git').exists() for p in directory.parents):
        raise ValueError('Prepara la copia fuera del repositorio')
    rehearsal = rehearse_restore(backup)
    directory.mkdir(mode=0o700)
    try:
        path = directory / DB_NAME
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(backup.as_uri() + '?mode=ro', uri=True)) as source, \
                closing(sqlite3.connect(path)) as target:
            source.backup(target)
        verify_database(path)
        if logical_fingerprint(path) != rehearsal['logical_sha256']:
            raise ValueError('La copia no coincide con el respaldo ensayado')
        info = path.stat()
        with os.fdopen(os.open(directory / MARKER, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as file:
            json.dump(dict(dev=info.st_dev, ino=info.st_ino, created=time.time(), restore_tested=True), file)
        verify_copy(path)
        return dict(status='ready', restore_tested=True)
    except BaseException:
        shutil.rmtree(directory)
        raise


def review(directory, action, ident=None, *, incorrect=False):
    from core.local_routes_cli import SCOPE
    from core.memory.correction_routes import CorrectionStore
    from core.memory.route_confirmation_schema import PILOT, verify_route_confirmation_schema

    database, _ = verify_copy(Path(directory) / DB_NAME)
    uri = database.as_uri() + ('?mode=ro' if action == 'listar' else '?mode=rw')
    with closing(sqlite3.connect(uri, uri=True, timeout=0.5)) as conn:
        verify_route_confirmation_schema(conn)
        if action == 'listar':
            return [dict(id=r[0], estado=r[1], frase=r[2], entregas=r[3], objetivo=r[4], revocada=r[5])
                    for r in conn.execute(f'''SELECT p.candidate_id,p.outcome,p.evidence,p.shown,r.target,r.revoked
                        FROM {PILOT} p LEFT JOIN correction_routes_v1 r
                        ON r.confirmation='ruta-piloto-' || p.candidate_id AND r.scope=?
                        ORDER BY p.rowid''', (SCOPE,))]
        with conn:
            conn.execute('BEGIN IMMEDIATE')
            if not CorrectionStore(conn).revoke(confirmation='ruta-piloto-' + ident, scope=SCOPE):
                raise ValueError('No hay una ruta activa del piloto con esa identificación')
            if incorrect:
                conn.execute(f'UPDATE {PILOT} SET incorrect=1 WHERE candidate_id=?', (ident,))
        return {'status': 'revoked'}


def revoke_provisional(directory, reference):
    """Retire a route on the verified pilot copy, keeping memory and evidence."""
    from core.memory.provisional_route_schema import install

    database, _ = verify_copy(Path(directory) / DB_NAME)
    with closing(sqlite3.connect(database.as_uri() + '?mode=rw', uri=True, timeout=0.5)) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        install(conn)
        if not conn.execute('SELECT 1 FROM provisional_routes_shadow_v1 WHERE referencia=?',
                            (reference,)).fetchone():
            raise ValueError('No existe esa referencia de ruta provisional')
        conn.execute('INSERT OR IGNORE INTO provisional_route_revocation_v1 (referencia) VALUES (?)',
                     (reference,))
    return {'status': 'revoked', 'reference': reference}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    stage = sub.add_parser('preparar')
    stage.add_argument('backup', type=Path)
    stage.add_argument('directory', type=Path)
    sub.add_parser('listar').add_argument('directory', type=Path)
    revoke = sub.add_parser('revocar')
    revoke.add_argument('directory', type=Path)
    revoke.add_argument('ident')
    revoke.add_argument('--incorrecta', action='store_true')
    provisional = sub.add_parser('revocar-provisional')
    provisional.add_argument('directory', type=Path)
    provisional.add_argument('reference')
    args = parser.parse_args()
    if args.action == 'revocar-provisional':
        print(json.dumps(revoke_provisional(args.directory, args.reference), ensure_ascii=False))
        return
    result = prepare(args.backup, args.directory) if args.action == 'preparar' else review(
        args.directory, args.action, getattr(args, 'ident', None), incorrect=getattr(args, 'incorrecta', False))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
