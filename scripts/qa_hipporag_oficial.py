"""Run the official HippoRAG arm on the frozen corpus; no backend substitutes."""
import argparse
import asyncio
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter_ns

from qa_torneo_ampliado import FIXTURE, route

REV = 'd5c8329422e0a0b834a15874545cb6a74b4f9b26'


def check_checkout(path):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(path), *args], text=True).strip()

    if git('rev-parse', 'HEAD') != REV or git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError(f'Se requiere el checkout oficial limpio en {REV}')
    return path.resolve() / 'src'


async def run(args):
    src = check_checkout(args.checkout)
    sys.path.insert(0, str(src))
    from hipporag import HippoRAG
    from hipporag.utils.config_utils import BaseConfig
    import hipporag
    if not Path(hipporag.__file__).resolve().is_relative_to(src):
        raise RuntimeError('El módulo cargado no proviene del checkout fijado')

    raw = FIXTURE.read_bytes()
    fixture = json.loads(raw)
    texts = {text: key for key, text, _ in fixture['documentos']}
    if len(texts) != len(fixture['documentos']):
        raise ValueError('El brazo requiere textos fuente distintos para preservar identidades')
    local = json.loads(FIXTURE.with_name('resultado.json').read_text())
    digest = hashlib.sha256(raw).hexdigest()
    if local['sha256'] != digest or local['semillas'] != fixture['semillas']:
        raise ValueError('La traza local no corresponde al corpus y semillas congelados')
    output = dict(sha256=digest, commit_hipporag=REV, llm=args.llm, embedding=args.embedding, corridas=[])
    for i, seed in enumerate(fixture['semillas']):
        with tempfile.TemporaryDirectory(prefix='hipporag-torneo-') as folder:
            config = BaseConfig(seed=seed, temperature=0, retrieval_top_k=1)
            started = perf_counter_ns()
            with HippoRAG(global_config=config, save_dir=folder, llm_model_name=args.llm,
                          embedding_model_name=args.embedding, embedding_provider='openai',
                          llm_base_url=args.llm_url, embedding_base_url=args.embedding_url) as engine:
                engine.index(docs=list(texts))
                ms_index = (perf_counter_ns()-started)/1e6

                async def search(query, _keywords, _initial):
                    solution = engine.retrieve(queries=[query], num_to_retrieve=1)[0]
                    if len(solution.docs) > 1 or any(text not in texts for text in solution.docs):
                        raise RuntimeError('HippoRAG devolvió texto no identificable en el corpus congelado')
                    return [dict(concepto=texts[t], contenido=t) for t in solution.docs], {}

                cases = {case['id']: await route(search, case, fixture['presupuesto']) for case in fixture['casos']}
            paired = {}
            for arm in ('c3', 'sin_canal2'):
                comparison = {}
                for k, row in cases.items():
                    prior = local['corridas'][i][arm][k]['fuente']
                    got = row['fuente']
                    comparison[k] = None if got is None else int(prior) - int(got)
                paired[arm] = comparison
            output['corridas'].append(dict(semilla=seed, ms_indexacion=ms_index, casos=cases, delta_biorag=paired))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkout', type=Path, required=True)
    for name in ('llm', 'embedding', 'llm-url', 'embedding-url'):
        parser.add_argument('--'+name, required=True)
    args = parser.parse_args()
    with redirect_stdout(sys.stderr):
        result = asyncio.run(run(args))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
