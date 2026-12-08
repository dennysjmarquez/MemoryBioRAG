import json
from pathlib import Path
import subprocess
import sys

from scripts.experimentos.medir_injerto_lexico import store
from scripts.experimentos.medir_neurona_cortical import ARMS, fit, ranked, summarize
import numpy as np


def test_margin_and_abstention():
    matrix = np.array([[1., 1.], [1., 0.], [0., 0.]])
    w = fit([(matrix[0], matrix[1])], 2)
    assert ranked(['target', 'distractor', 'unknown'], matrix, w, .05) == ['target']


def test_replay(tmp_path):
    source = tmp_path / 'source.db'
    with store(source) as db:
        for node, text in [('disk', 'volumen almacenamiento agotado'),
                           ('battery', 'circuito batería agotada'), ('anchor','operación del volumen')]:
            db.percibir_corto_plazo(node, text)
            db.consolidar_concepto(node)
    before = source.read_bytes()
    cases = tmp_path / 'cases.json'
    cases.write_text(json.dumps([dict(target='disk', train=dict(text='sin capacidad', context='volumen'),
        heldout=dict(text='agotado', context='almacenamiento', anchors=['anchor']),
        hard_negatives=['battery'], negatives=[dict(text='circuito batería')])]))
    script = Path(__file__).resolve().parents[1] / 'scripts/experimentos/medir_neurona_cortical.py'
    result = subprocess.run([sys.executable, str(script), '--db', str(source), '--cases', str(cases)],
                            check=True, capture_output=True, text=True)
    report = json.loads(result.stdout)
    assert set(report['summary']) == set(ARMS)
    assert set(report['runs']) == {'original','unrelated','collision'}
    assert len(report['runs']['original']['rows']) == 3
    assert report['runs']['unrelated']['rows'][0]['metrics']['model_inspected'] == 35
    assert report['runs']['original']['pretrain_pairs'] == 4
    assert report['runs']['original']['finetune_pairs'] == 1
    assert source.read_bytes() == before


def test_rescue_categories():
    common = dict(kind='heldout', target='disk', base=[], graft_pool_hit=False,
                  arms={'modelo': ['disk']})
    rows = [dict(common, pool_hit=True), dict(common, pool_hit=False),
            dict(common, pool_hit=True, base=['disk'])]
    data = {m: {'rows': rows} for m in ('original', 'unrelated', 'collision')}
    metrics = summarize(data)['modelo']
    assert metrics['exclusive'] == metrics['top5_rescue'] == 1
    assert metrics['top5_changes'] == {'unrelated': 0, 'collision': 0}
