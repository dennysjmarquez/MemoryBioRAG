#!/usr/bin/env python3
"""Run the two-phase route audit on an isolated, synthetic eight-episode bank."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.experimentos.medir_injerto_lexico import store


def main():
    with TemporaryDirectory(prefix='rutas-humo-') as directory:
        root = Path(directory)
        db = root / 'toy.db'
        os.environ.update(BIORAG_PATH=str(root / 'not-live.db'), OPENBLAS_NUM_THREADS='1',
                          BIORAG_NLTK_AUTO_DOWNLOAD='0')
        rows = []
        with store(db) as memory:
            for i in range(9):
                node = f'toy{i}'
                memory.percibir_corto_plazo(node, f'volumen almacenamiento agotado unidad{i}')
                memory.consolidar_concepto(node)
                rows.append(dict(episode_at=f'2025-01-{i+1:02}T00:00:00Z', episode_id=node,
                                 target=node, split='taught', train=dict(text=f'qqzzvvu xzvvzz caso{i}', context='servidor'),
                                 success=f'volumen agotado unidad{i}',
                                 heldout=dict(text=f'agotamiento volumen caso{i}', context='servidor'),
                                 negatives=[dict(text=f'circuito batería otro{i}', context='hardware')],
                                 hard_negatives=['alternate']))
        pool, exposed, manifest = (root / name for name in ('pool.json', 'exposed.json', 'manifest.json'))
        pool.write_text(json.dumps(rows))
        exposed.write_text(json.dumps(rows[:1]))
        cmd = [sys.executable, str(ROOT / 'scripts/experimentos/auditar_cortical_mcp.py'), '--routes-only',
               '--db', str(db), '--cases', str(pool), '--exclude-exposed', str(exposed),
               '--clock-utc', '2026-12-05T12:00:00Z']
        subprocess.run(cmd + ['--freeze', str(manifest)], check=True, timeout=120)
        run = subprocess.run(cmd + ['--frozen-manifest', str(manifest)], check=True,
                             stdout=subprocess.PIPE, text=True, timeout=120)
        report = json.loads(run.stdout)['latent']
        assert [row['episodio'] for row in report['episodes']] == [f'E{i:02}' for i in range(1, 9)]
        assert sum(report['paired_discordance'].values()) == 8
        assert any(row['sin_rutas'] is False and row['activa'] is True and row['revocada'] is False
                   and row['exclusiva'] and row['revocacion_limpia'] and row['base_intacta']
                   and row['referencias_obsoletas_sugeridas'] == dict(editada=False, borrada=False, dormida=False)
                   for row in report['episodes'])
        assert report['heldout_transfer']['base_changes'] == 0
        assert report['dictamen'] == 'fracaso'
        diagnostic = subprocess.run(cmd + ['--frozen-manifest', str(manifest), '--diagnose-admission'],
                                    check=True, stdout=subprocess.PIPE, text=True, timeout=120)
        data = json.loads(diagnostic.stdout)
        assert data['diagnostic_only'] is True and 'latent' not in data
        assert data['admission']['episodes'] == 8
        assert data['admission']['admitted'] == report['action_admitted']
        assert data['admission']['not_admitted'] == report['action_not_admitted']
        assert all(f'toy{i}' not in diagnostic.stdout for i in range(9))
        negatives = subprocess.run(cmd + ['--frozen-manifest', str(manifest), '--diagnose-negative'],
                                   check=True, stdout=subprocess.PIPE, text=True, timeout=120)
        data = json.loads(negatives.stdout)
        assert data['diagnostic_only'] is True and 'latent' not in data
        assert data['negative']['promoted'] == report['action_promoted']
        assert data['negative']['probes']['negative_probes'] == report['heldout_transfer']['negatives_tested']
        assert not data['negative']['evidence_shapes']
        assert all(f'toy{i}' not in negatives.stdout for i in range(9))
        print(run.stdout)


if __name__ == '__main__':
    main()
