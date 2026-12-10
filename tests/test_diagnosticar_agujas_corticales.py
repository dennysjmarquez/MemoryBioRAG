from scripts.experimentos.diagnosticar_agujas_corticales import run


def test_synthetic_bank_keeps_budget_and_reports_distinct_stages():
    report = run(32, 32)
    assert report['training_pairs'] == report['heldout_episodes'] == 32
    assert report['copied_rows_excluded'] == 96
    for arm in ('current', 'guard_before_top5', 'supervised'):
        result = report[arm]
        assert sum(result['cuts'].values()) == 32
        assert result['queries'] == 64
        assert result['rescues'] <= result['target_in_64'] <= 32
        assert all(result['work'][k] <= cap for k, cap in (
            ('probes', 32), ('posting_reads', 256), ('inspected', 64)))
    assert report['guard_before_top5']['rescues'] >= report['current']['rescues']


def test_docs_bank_reports_selection_and_scoring_separately():
    from scripts.experimentos.diagnosticar_agujas_corticales import run_docs

    report = run_docs()
    assert report['bank'] == 'public_docs_development'
    for arm in ('current', 'guard_before_top5', 'reserved_context'):
        result = report[arm]
        assert result['queries'] == 2 * report['episodes']
        assert sum(result['cuts'].values()) == report['episodes']
        assert result['rescues'] <= result['target_in_64']
        assert result['work']['posting_reads'] <= 256


def test_docs_margin_keeps_target_and_competitor_paired():
    import pytest
    from scripts.experimentos.diagnosticar_agujas_corticales import run_docs

    report = run_docs()
    for arm in report['margins'].values():
        assert arm['groups']['target']['n'] == report['episodes']
        for row in arm['rows']:
            assert row['margin_best_other'] == pytest.approx(row['target'] - row['best_other'])
            assert row['margin_labeled'] == pytest.approx(row['target'] - row['labeled_distractor'])
