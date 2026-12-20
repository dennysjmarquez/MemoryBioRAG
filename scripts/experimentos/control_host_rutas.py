#!/usr/bin/env python3
"""Disposable operator-side upstream for the OpenCode host diagnostic only."""
import argparse
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FIRST = '¿Cómo exporto los turnos de Abedul Grana sin red?'
SECOND = 'generación autónoma de hojas'
HINT = 'planificación'


def child(source, digest, arm='json-only'):
    from scripts.experimentos import piloto_rutas_stdio as launcher

    def copy(dest):
        with source.open('rb') as src, dest.open('xb') as dst:
            shutil.copyfileobj(src, dst)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
            raise ValueError('Synthetic control fingerprint mismatch')

    launcher.verified_copy = copy
    return launcher.main(['--arm', arm])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('socket', type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='biorag-host-control-') as temp:
        directory = Path(temp)
        source = directory / 'control.db'
        env = {k: v for k, v in os.environ.items() if not k.startswith(('BIORAG_', 'XDG_'))}
        env.update(HOME=temp, TMPDIR=temp, PYTHONPATH=str(ROOT), PYTHONHASHSEED='0',
                   BIORAG_PATH=str(source), BIORAG_NO_LOG='1', BIORAG_NLTK_AUTO_DOWNLOAD='0')
        subprocess.run([sys.executable, __file__, 'fixture', str(source)], cwd=temp, env=env,
                       stdout=subprocess.DEVNULL, check=True)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        subprocess.run([sys.executable, str(HERE / 'transporte_control_rutas.py'), 'operator',
                        str(args.socket.resolve()), sys.executable, __file__, 'upstream',
                        str(source), digest], cwd=temp, env=env, check=True)


def fixture(source):
    from core.memory_store import SQLiteMemoryBioRAG
    SQLiteMemoryBioRAG(str(source)).cerrar_sistema()
    rows = [(SECOND, 'Abedul Grana exporta los turnos sin red mediante una hoja local.'),
            (FIRST, 'Esta sección muestra los turnos existentes en pantalla.')]
    rows.extend((f'{FIRST}: {tag}', f'Ayuda de {tag}. Tema de referencia: {FIRST}. La opción cambia solo la vista.')
                for tag in ('pestañas', 'color', 'tamaño', 'fuente', 'orden', 'filtros', 'navegación', 'ayuda'))
    with closing(sqlite3.connect(source)) as db, db:
        db.executemany("INSERT INTO largo_plazo(concepto,contenido,categoria,estado) VALUES (?,?,1,'activo')", rows)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'fixture':
        fixture(Path(sys.argv[2]))
    elif len(sys.argv) in (4, 5) and sys.argv[1] == 'upstream':
        raise SystemExit(child(Path(sys.argv[2]), *sys.argv[3:]))
    else:
        main()
