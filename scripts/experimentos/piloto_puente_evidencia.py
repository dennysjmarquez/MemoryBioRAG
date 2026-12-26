"""Experimental lexical bridge: independent cue groups must agree on one memory."""
from collections import defaultdict
import re
import sqlite3


def terms(text):
    return set(re.findall(r'\w+', text.casefold()))


def bridge(conn, groups, limit=5):
    """Retrieve from independent postings. Return matched evidence per cue group."""
    if len(groups) < 2 or any(not group for group in groups):
        return []
    hits = []
    for group in groups:
        matches = defaultdict(set)
        marks = ','.join('?' for _ in group)
        for node, term in conn.execute(
            f'SELECT node, term FROM posting WHERE term IN ({marks})', tuple(group)
        ):
            matches[node].add(term)
        hits.append(matches)
    common = set.intersection(*(set(group) for group in hits))
    return [(node, [sorted(group[node]) for group in hits]) for node in sorted(common)[:limit]]


def main():
    corpus = {
        'storage': 'pytest clon almacenamiento agotado directorio temporal',
        'restart': 'pytest daemon reinicio proceso caché',
        'reindex': 'pytest snapshot índice reconstrucción',
        'animal': 'felino doméstico ronronea',
        'wild': 'felino salvaje ruge',
        'color': 'pigmento escarlata cálido',
        'flower': 'tulipán escarlata jardín',
    }
    cases = [
        ('ensayo copias sin capacidad', [{'pytest'}, {'clon'}, {'agotado'}], 'storage'),
        ('verificación servicio vuelto a lanzar', [{'pytest'}, {'daemon'}, {'reinicio'}], 'restart'),
        ('evaluación regenerar catálogo', [{'pytest'}, {'índice'}, {'reconstrucción'}], 'reindex'),
        ('minino de casa', [{'felino'}, {'doméstico'}], 'animal'),
        ('tinte bermellón', [{'pigmento'}, {'escarlata'}], 'color'),
        ('tinte bermellón de jardín', [{'pigmento'}, {'escarlata'}, {'jardín'}], None),
        ('minino de casa que brama', [{'felino'}, {'doméstico'}, {'ruge'}], None),
    ]
    with sqlite3.connect(':memory:') as conn:
        conn.execute('CREATE TABLE posting(term TEXT, node TEXT, PRIMARY KEY(term,node))')
        conn.executemany('INSERT INTO posting VALUES (?,?)',
                         [(term, node) for node, text in corpus.items() for term in terms(text)])
        for cue, groups, expected in cases:
            literal = [node for node, text in corpus.items() if terms(text) & terms(cue)]
            found = bridge(conn, groups)
            print(cue, 'literal=', literal, 'bridge=', found)
            assert [node for node, _ in found] == ([expected] if expected else [])


if __name__ == '__main__':
    main()
