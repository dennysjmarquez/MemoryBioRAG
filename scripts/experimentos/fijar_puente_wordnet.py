"""Compile experimental phrase pairs from learning anchors, without test queries."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from core.memory.route_cue_equivalences import load_equivalences
from core.memory.route_synset_bridge import unique_synset_bridges


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('anchors', type=Path, help='JSON list of learned anchor phrases; never test turns')
    parser.add_argument('corpora', type=Path, help='Local directory containing wordnet.zip and omw-1.4.zip')
    parser.add_argument('output', type=Path, help='New JSON map path')
    parser.add_argument('--idioma', choices=('es', 'en'), default='es',
                        help='Language of the learned anchors; one language per map')
    args = parser.parse_args()
    locale = {'es': 'spa', 'en': 'eng'}[args.idioma]
    if args.anchors.stat().st_size > 16384:
        parser.error('invalid anchor input size')
    anchor_bytes = args.anchors.read_bytes()
    anchors = json.loads(anchor_bytes)
    if not isinstance(anchors, list) or len(anchors) > 64 or not all(
            isinstance(anchor, str) and 0 < len(anchor) <= 100 for anchor in anchors):
        parser.error('expected at most 64 short anchor phrases')

    import nltk
    from nltk.corpus import wordnet

    with TemporaryDirectory(prefix='biorag-wordnet-') as directory:
        corpora = Path(directory) / 'corpora'
        corpora.mkdir()
        manifest = {}
        for filename in ('wordnet.zip', 'omw-1.4.zip'):
            archive = corpora / filename
            shutil.copyfile(args.corpora / filename, archive)
            with archive.open('rb') as handle:
                manifest[filename] = hashlib.file_digest(handle, 'sha256').hexdigest()
        nltk.data.path[:] = [directory]  # no ambient resource fallback or downloads
        def senses(phrase):
            return {sense.name() for sense in wordnet.synsets(phrase.replace(' ', '_'), lang=locale)}

        def renderings(sense):
            return [name.replace('_', ' ') for name in wordnet.synset(sense).lemma_names(locale)]

        pairs = unique_synset_bridges(anchors, senses=senses, renderings=renderings)
        data = (json.dumps(pairs, sort_keys=True, ensure_ascii=False) + '\n').encode()
        validation = Path(directory) / 'map.json'
        validation.write_bytes(data)
        load_equivalences(validation)
        with args.output.open('xb') as handle:
            handle.write(data)
    print(json.dumps({'anclas': len(anchors), 'pares': len(pairs), 'nltk': nltk.__version__, 'idioma': args.idioma,
                      'anclas_sha256': hashlib.sha256(anchor_bytes).hexdigest(),
                      'mapa_sha256': hashlib.sha256(data).hexdigest(), 'recursos': manifest}, sort_keys=True))


if __name__ == '__main__':
    main()
