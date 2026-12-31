import hashlib
import json

import pytest

from scripts.experimentos import ejecutor_super_vl as runner
from scripts.experimentos import paquete_local_super_vl as package


def test_join_preserves_sealed_order_and_keeps_text_out_of_summary(tmp_path, monkeypatch):
    reference = tmp_path / 'reference'
    reference.write_bytes(b'synthetic fixture')
    digest = hashlib.sha256(reference.read_bytes()).hexdigest()
    monkeypatch.setattr(runner, 'REFERENCE_SHA256', digest)
    monkeypatch.setattr(package, 'REFERENCE_SHA256', digest)
    rows = [dict(codigo=f'{20-i:010x}', orden=i, brazo=arm, etiqueta=label)
            for i, (arm, label) in enumerate([(arm, label) for arm in runner.ARMS
                                             for label in runner.LABELS for _ in range(3)], 1)]
    schedule = tmp_path / 'schedule'
    schedule.write_text(json.dumps(dict(referencia_sha256=digest, ensayos=rows)))
    seal = tmp_path / 'seal'
    seal.write_text(hashlib.sha256(schedule.read_bytes()).hexdigest() + '  ignored-file-name\n')
    entries = tmp_path / 'entries'
    private = {row['codigo']: dict(pregunta_original=f'local-text-{i}', reformulacion='r', pistas='p')
               for i, row in enumerate(reversed(rows))}
    entries.write_text(json.dumps(private))
    output = tmp_path / 'operator.json'
    params = dict(reference=reference, schedule=schedule, seal=seal, entries=entries, output=output)
    summary = package.build_package(**params)
    assert summary == dict(status='verified', trials=12, notice=6, json_only=6)
    assert 'local-text-' not in json.dumps(summary)
    assert json.loads(output.read_text())['trials'] == [{**row, **private[row['codigo']]} for row in rows]
    assert output.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        package.build_package(**params)
    (tmp_path / '.git').mkdir()
    with pytest.raises(ValueError, match='outside Git'):
        package.build_package(**params)
    (tmp_path / '.git').rmdir()
    schedule.write_text(schedule.read_text() + ' ')
    with pytest.raises(ValueError, match='fingerprint'):
        package.build_package(**params)
