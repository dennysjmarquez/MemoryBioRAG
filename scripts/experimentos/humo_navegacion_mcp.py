"""Migrate and restart stdio MCP on an isolated SQLite backup (no production flags)."""
import argparse
import hashlib
import os
from pathlib import Path
import sqlite3
import sys
from contextlib import closing
from tempfile import TemporaryDirectory

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from core.mcp_server.route_navigation import FLAG, install


async def check(source):
    root = Path(__file__).resolve().parents[2]
    digest = hashlib.sha256(source.read_bytes()).digest()
    with TemporaryDirectory(prefix='navigation-mcp-') as directory:
        dbpath = Path(directory) / 'copy.db'
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro', uri=True)) as src, \
             closing(sqlite3.connect(dbpath)) as db:
            src.backup(db)
            original = db.execute('SELECT count(*) FROM largo_plazo').fetchone()
            for _ in range(2):
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    install(db)
            assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
            assert not db.execute('PRAGMA foreign_key_check').fetchall()
            assert db.execute('SELECT count(*) FROM largo_plazo').fetchone() == original
        initial = None
        for active in (False, True, False):
            env = {k: os.environ[k] for k in ('PATH','LANG') if k in os.environ}
            env.update(HOME=directory, TMPDIR=directory, PYTHONPATH=str(root), BIORAG_PATH=str(dbpath),
                       BIORAG_RUTAS_MODO='off', BIORAG_RUTA_PROVISIONAL='1',
                       BIORAG_NO_LOG='1', BIORAG_NLTK_AUTO_DOWNLOAD='0', PYTHONNOUSERSITE='1')
            if active:
                env[FLAG] = '1'
            cmd = StdioServerParameters(command=sys.executable, args=[str(root/'mcp_server.py')], env=env, cwd=directory)
            with anyio.fail_after(90):
                async with stdio_client(cmd) as (reader, writer), ClientSession(reader, writer) as client:
                    await client.initialize()
                    names = {t.name for t in (await client.list_tools()).tools}
                    assert ('feedback_navegacion' in names) == active
                    if initial is None:
                        initial = names
                    else:
                        assert initial == names - {'feedback_navegacion'}
                    result = await client.call_tool('recordar', dict(query='memoria proyecto', sustantivos_clave='memoria'))
                    assert result.content and not result.isError
            if active:
                with closing(sqlite3.connect(dbpath)) as db, db:
                    db.execute('CREATE TABLE humo_escritura_posterior (valor TEXT)')
                    db.execute("INSERT INTO humo_escritura_posterior VALUES ('conservar')")
        with closing(sqlite3.connect(dbpath)) as db:
            assert db.execute('SELECT valor FROM humo_escritura_posterior').fetchone() == ('conservar',)
            assert db.execute('PRAGMA quick_check').fetchone() == ('ok',)
    assert hashlib.sha256(source.read_bytes()).digest() == digest
    print('OK: migración dos veces, integrity/FK, stdio apagado→encendido→apagado, escritura posterior intacta')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    anyio.run(check, p.parse_args().source.resolve())
