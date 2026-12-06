"""Resume bloques completos de la QA pareada, sin publicar identificadores."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def summarize(path, policies):
    groups = defaultdict(dict)
    lines = path.read_text().splitlines(keepends=True)
    for line in lines:
        # Una corrida viva puede estar escribiendo la última línea.
        if not line.endswith('\n'):
            break
        row = json.loads(line)
        key = (row['mode'], row['id'])
        policy = row['policy']
        if policy in groups[key] or policy not in policies:
            raise ValueError(f'Brazo inesperado o duplicado: {policy}')
        groups[key][policy] = row
    complete = {key: arms for key, arms in groups.items() if arms.keys() == policies}
    metrics = defaultdict(lambda: defaultdict(Counter))
    for (mode, _), arms in complete.items():
        hist = arms['hist']
        historic = {tuple(x) for x in hist['served']}
        for policy, row in arms.items():
            extra = historic - {tuple(x) for x in row['served']}
            if extra != {tuple(x) for x in row['extra']}:
                raise ValueError('La traza no coincide con la pérdida pareada')
            metrics[mode][policy].update(
                episodios=1, objetivo=int(row['target']),
                victorias=int(row['target'] and not hist['target']),
                derrotas=int(hist['target'] and not row['target']),
                con_perdida=int(bool(extra)), senuelos=int(row['decoy']),
                objetivo_nacio=int(row['target_born']), nacimientos=row['born'],
                elegibles=row['eligible'])
    return dict(bloques_completos=len(complete), bloques_incompletos=len(groups)-len(complete),
                por_modo=metrics)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    parser.add_argument('--policies', default='hist,neurona,capacidad,p25,hibrida,p50,subumbral')
    args = parser.parse_args()
    print(json.dumps(summarize(args.trace, set(args.policies.split(','))), indent=2))
