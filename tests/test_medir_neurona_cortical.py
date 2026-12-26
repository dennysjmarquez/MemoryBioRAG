import json
from pathlib import Path
import subprocess
import sys

from scripts.experimentos.medir_injerto_lexico import store
from scripts.experimentos.medir_neurona_cortical import ARMS, fit, fuse, ranked, summarize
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
    result = subprocess.run([sys.executable, str(script), '--db', str(source), '--cases', str(cases), '--compare-hybrid', '--min-score', '0.30'],
                            check=True, capture_output=True, text=True)
    report = json.loads(result.stdout)
    assert set(report['summary']) == set(ARMS)
    assert report['min_score'] == .30
    for mode in report['hybrid_summary'].values():
        assert mode['max_work']['probes'] <= 32
        assert mode['max_work']['posting_reads'] <= 256
        assert mode['max_work']['inspected'] <= 64
    assert set(report['runs']) == {'original','unrelated','collision'}
    assert len(report['runs']['original']['rows']) == 3
    assert report['runs']['unrelated']['rows'][0]['metrics']['model_inspected'] == 35
    assert report['runs']['original']['pretrain_pairs'] == 4
    assert report['runs']['original']['finetune_pairs'] == 1
    assert report['runs']['unrelated']['weights'] == report['runs']['original']['weights']
    assert report['runs']['collision']['pretrain_pairs'] == 4
    assert report['summary']['modelo']['top5_changes']['unrelated'] == 0
    assert '0.0' in report['fusion_summary']['original']
    original = report['runs']['original']['rows']
    assert any(r['pool_hit'] for r in original)
    assert all(r['fusion_target_scored'] for r in original if r['pool_hit'])
    assert report['fusion_summary']['original']['0.0']['zero_bonus_drift'] == 0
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


def test_fusion_preserves_base_at_zero_and_adds_bonus():
    base = {str(i): 1-i*.1 for i in range(6)}
    assert fuse(base, {'5': 1.}, 0.) == ['0','1','2','3','4']
    assert '5' in fuse(base, {'5': 1., '4': -.5}, .25)
    assert 'foreign' not in fuse(base, {'foreign': 99.}, 1.)


def test_capture_includes_candidates_beyond_page(tmp_path):
    with store(tmp_path / 'ranking.db') as db:
        for i in range(8):
            node = f'archivo_volumen_{i}'
            db.percibir_corto_plazo(node, 'archivo volumen almacenamiento compartido')
            db.consolidar_concepto(node)
        captured = []
        db._capturar_ranking_pre_pagina = captured.extend
        top, _ = db.buscar_por_frase('archivo volumen', limite=5)
        assert len(top) == 5
        assert len(captured) > 5
        assert fuse(dict(captured), {}, 0.) == [node for node, _ in captured[:5]]
        assert captured[5][0] not in {row[0] for row in top}


def test_union_keeps_full_page_and_labels_filtered_rescue():
    from scripts.experimentos.medir_neurona_cortical import shadow_union, summarize_union

    base = ['a', 'b', 'c', 'd', 'e']
    union = shadow_union(base, ['b', 'target', 'target'])
    assert union == {'top5': base, 'supplemental': ['target']}
    row = dict(kind='heldout', target='target', base=base, raw_pool_hit=True,
               pool_hit=False, union=union)
    report = summarize_union({'original': {'rows': [row]}, 'unrelated': {'rows': [row]}})
    assert report['original']['supplemental']['rescues']['prepage_discard'] == 1
    assert report['original']['top5']['rescues']['prepage_discard'] == 0
    assert report['unrelated']['supplemental']['ordered_changes'] == 0
    assert shadow_union(['a'], ['target'])['top5'] == ['a', 'target']


def test_bounded_index_and_outside_raw_rescue():
    from scripts.experimentos.medir_neurona_cortical import BoundedIndex, Signals, grams, summarize_bounded

    def index(size):
        signals = Signals.__new__(Signals)
        signals.text = {'target': grams('almacenamiento volumen')}
        signals.text.update({f'filler{i}': grams('zzqq xxvv') for i in range(size)})
        signals.signatures = dict.fromkeys(signals.text, set())
        return BoundedIndex(signals)

    query = {'text': 'almacenamiento'}
    args = (query, np.array([0., 1., 0., 0.]), 1)
    audit = {"target": "target"}
    top, work = index(0).search(*args, audit=audit)
    assert audit["stage"] == "top5" and audit["shortlist_rank"] == 1
    assert index(1000).search(*args) == (top, work)
    assert top == ['target'] and work['inspected'] == 1
    assert work['posting_reads'] <= 256 and work['probes'] <= 32
    row = dict(kind='heldout', target='target', base=[], pool_hit=False,
               raw_pool_hit=False, bounded=top, bounded_work=dict(work, ms=0.))
    stats = summarize_bounded({'original': {'rows': [row]}})['original']
    assert stats['outside_raw_cases'] == stats['rescues']['outside_raw_pool'] == 1


def test_threshold_removes_negative_without_losing_rescues():
    from scripts.experimentos.medir_neurona_cortical import calibrate_threshold

    common = dict(base=[], pool_hit=False, raw_pool_hit=True,
                  bounded_work=dict(probes=1, posting_reads=1, inspected=1, ms=0.))
    rows = [dict(common, target='gold', kind='heldout', bounded_scores=[('gold', score)])
            for score in (.2, .3)]
    rows.append(dict(common, target='gold', kind='negative', bounded_scores=[('gold', .1)]))
    result = calibrate_threshold({k: {'rows': rows} for k in ('original', 'unrelated')})
    assert result['feasible_interval'] == {'min_inclusive': .1, 'max_exclusive': .2}
    assert result['grid']['0.1']['bounded']['original']['target_false_positives'] == 0
    assert result['grid']['0.1']['bounded']['original']['rescues']['prepage_discard'] == 2
    assert result['grid']['0.1']['union']['unrelated']['supplemental']['ordered_changes'] == 0
    rows[-1]['bounded_scores'] = [('gold', .2)]
    assert calibrate_threshold({'original': {'rows': rows}})['feasible_interval'] is None


def test_shared_selector_caps_caller_budget():
    import sqlite3
    from contextlib import closing

    from core.memory.cortical_selector import BoundedIndex, Signals

    tokens = [f'pista{i:02}' for i in range(32)]
    with closing(sqlite3.connect(':memory:')) as conn:
        conn.execute('CREATE TABLE largo_plazo(concepto, contenido, sinonimos, sustantivos_clave, estado)')
        conn.executemany('INSERT INTO largo_plazo VALUES (?,?,?,?,?)', [
            (f'recuerdo{i:02}_{j}', token, token, '', 'activo')
            for i, token in enumerate(tokens) for j in range(12)
        ])
        selector = BoundedIndex(Signals(conn), hybrid=True)
    _, work = selector.search(dict(text=' '.join(tokens), context='contexto independiente'),
                              np.ones(4), budget=1000)
    assert work['probes'] == 32
    assert work['posting_reads'] <= 256
    assert work['inspected'] == 64
