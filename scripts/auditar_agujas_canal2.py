"""Single-feature ablation on synthetic C3 retrieval, without retraining."""
import json

from qa_orden_canal2 import ejecutar
from core.memory.anchor_c2 import _FEATURES


def main():
    params = dict(distractores=True, invertir=True)
    base = ejecutar(**params)
    report = {}
    for needle in _FEATURES:
        alt = ejecutar(**params, omitir_aguja=needle)
        report[needle] = {}
        for lang, group in base['metricas'].items():
            after = {x['id']: x for x in alt['metricas'][lang]['casos']}
            pairs = [(x['id'], x['puestos']['ancla'], after[x['id']]['puestos']['ancla']) for x in group['casos']]
            report[needle][lang] = dict(
                gana_top1=[i for i,a,b in pairs if a != 1 and b == 1],
                pierde_top1=[i for i,a,b in pairs if a == 1 and b != 1],
                entra_top5=[i for i,a,b in pairs if a is None and b is not None],
                sale_top5=[i for i,a,b in pairs if a is not None and b is None],
                mrr_base=group['metricas']['ancla']['MRR5'],
                mrr_ablacion=alt['metricas'][lang]['metricas']['ancla']['MRR5'],
            )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
