"""Synthetic proof of mechanism: typed lookup, not natural-language parsing."""
import sqlite3

ALIASES = {'felino': 'gato', 'minino': 'gato', 'hogar': 'casa',
           'can': 'perro', 'resguarda': 'protege', 'cuida': 'protege'}
NODES = [('gato', 'protege', 'casa'), ('casa', 'protege', 'gato'),
         ('perro', 'protege', 'casa'), ('gato', 'visita', 'casa'),
         ('perro', 'visita', 'gato'), ('gato', 'protege', 'perro')]
CASES = [('minino resguarda hogar', [1]), ('hogar cuida felino', [2]),
         ('can resguarda hogar', [3]), ('felino visita hogar', [4]),
         ('can visita minino', [5]), ('minino cuida can', [6]),
         ('hogar visita minino', []), ('can visita hogar', []),
         ('minino protege', [1, 6])]


def main():
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE episodio (s TEXT, r TEXT, o TEXT)')
        db.execute('CREATE INDEX llave ON episodio(s,r,o)')
        db.executemany('INSERT INTO episodio VALUES (?,?,?)', NODES)
        good = [0, 0, 0]
        for text, expected in CASES:
            words = text.split()
            canonical = [ALIASES.get(w, w) for w in words]
            clause = 's=? AND r=?' + (' AND o=?' if len(words) == 3 else '')
            literal = [i for i, in db.execute(f'SELECT rowid FROM episodio WHERE {clause} ORDER BY rowid', words)]
            bag = [i for i, node in enumerate(NODES, 1) if set(canonical) <= set(node)]
            typed = [i for i, in db.execute(f'SELECT rowid FROM episodio WHERE {clause} ORDER BY rowid', canonical)]
            print(text, 'literal=', literal, 'sin_roles=', bag, 'con_roles=', typed)
            for i, result in enumerate((literal, bag, typed)):
                good[i] += result == expected
        print('Exactitud de conjuntos:', good, '/', len(CASES))
        assert good == [2, 5, 9]


if __name__ == '__main__':
    main()
