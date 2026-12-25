"""Run value-added checks against disposable SQLite snapshots only."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from time import monotonic

from core.memory.route_cue_candidates import select_cues
from core.memory.route_cue_store import key


def verified_cues(database, target, question, *, lexical_anchors=()):
    deadline = monotonic() + 40
    root = Path(__file__).resolve().parents[2]
    try:
        with tempfile.TemporaryDirectory(prefix='biorag-cue-') as name:
            scratch = Path(name)
            seed = scratch / 'seed.db'
            with closing(sqlite3.connect(Path(database).resolve().as_uri() + '?mode=ro', uri=True)) as src, \
                 closing(sqlite3.connect(seed)) as dst:
                def progress(*_):
                    if monotonic() >= deadline:
                        raise TimeoutError
                src.backup(dst, pages=64, progress=progress)
            env = {k: os.environ[k] for k in ('PATH', 'LANG', 'SYSTEMROOT') if k in os.environ}
            env.update(HOME=name, TMPDIR=name, PYTHONPATH=str(root), BIORAG_NO_LOG='1',
                       BIORAG_NLTK_AUTO_DOWNLOAD='0', BIORAG_PATH=str(scratch / 'probe.db'))

            def miss(fragment):
                import shutil
                remaining = deadline - monotonic()
                if remaining <= 0:
                    return None
                for suffix in ('', '-wal', '-shm', '-journal'):
                    (scratch / ('probe.db' + suffix)).unlink(missing_ok=True)
                shutil.copyfile(seed, env['BIORAG_PATH'])
                try:
                    run = subprocess.run([sys.executable, '-m', __name__], cwd=name, env=env,
                                         input=json.dumps([fragment, target]), text=True,
                                         capture_output=True, timeout=remaining, check=True)
                    return json.loads(run.stdout.splitlines()[-1])
                except (subprocess.SubprocessError, OSError, ValueError, IndexError):
                    return None

            return select_cues(question, miss, lexical_anchors=lexical_anchors)
    except (OSError, sqlite3.Error):
        return ()


def _main():
    from core.mcp_server._shared import _sustantivo_valido
    from core.mcp_server.route_provisional import visible_concepts
    from core.mcp_server.search import _recordar_impl

    fragment, target = json.load(sys.stdin)
    nouns = ','.join(dict.fromkeys(word for word in key(fragment).split()
                                   if _sustantivo_valido(word)))
    if not nouns:
        print('null')
        return
    text = _recordar_impl(query=fragment, sustantivos_clave=nouns, usar_correcciones=False)
    result = json.loads(text[text.index('{'):])
    print(json.dumps(target not in visible_concepts(result) if 'resultados' in result else None))


if __name__ == '__main__':
    _main()
