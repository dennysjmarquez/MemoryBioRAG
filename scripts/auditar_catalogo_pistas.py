"""Aggregate-only, read-only title catalogue audit; does not measure retrieval."""
import argparse
from collections import Counter
import html
import json
from pathlib import Path
import re
import sqlite3
from statistics import median
from time import perf_counter_ns
import unicodedata

LEGACY = re.compile(r'^\s*(?:expediente|memorando|acta|ficha|registro|informe) ([^\W\d_]{5,})\.', re.I)
MARKDOWN = re.compile(r'^\s*#\s+([^\n]+)', re.I)
HTML = re.compile(r'^\s*<(title|h1)\b[^>]*>([^<>]+)</\1>', re.I)


def normalize(value):
    return ' '.join(unicodedata.normalize('NFKC', html.unescape(value)).casefold().split())


def explicit(text):
    if match := MARKDOWN.match(text):
        return match[1].rstrip('#').strip()
    if match := HTML.match(text):
        return match[2]
    return ''


def audit(path, repeats=9):
    if repeats < 1:
        raise ValueError('repeats debe ser positivo')
    with sqlite3.connect(path.resolve(strict=True).as_uri() + '?mode=ro', uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        columns = {row[1].casefold() for row in db.execute('PRAGMA table_info(largo_plazo)')}
        dedicated = next((c for c in ('titulo', 'title', 'título') if c in columns), None)
        title_sql = f'"{dedicated}"' if dedicated else "''"
        sql = (f"SELECT substr(COALESCE(contenido,''),1,512), {title_sql} "
               "FROM largo_plazo WHERE estado='activo'")
        result = dict(activos=db.execute("SELECT count(*) FROM largo_plazo WHERE estado='activo'").fetchone()[0],
                      columna_titulo=dedicated, repeticiones=repeats, catalogos={})
        for name in ('encabezado_actual', 'titulo_explicito'):
            times = []
            for _ in range(repeats):
                start = perf_counter_ns()
                counts = Counter()
                for prefix, stored in db.execute(sql):
                    if name == 'encabezado_actual':
                        found = LEGACY.match(prefix)
                        key = found[1].casefold() if found else ''
                    else:
                        key = normalize(stored or '') or normalize(explicit(prefix))
                    if key:
                        counts[key] += 1
                times.append((perf_counter_ns() - start) / 1e6)
            # Exact lookups only, with no SQLite or reference extraction in the timed loop.
            probes = list(counts) + ['\0absent']
            loops = 10000
            start = perf_counter_ns()
            hits = sum(counts.get(probes[i % len(probes)], 0) == 1 for i in range(loops))
            result['catalogos'][name] = dict(nodos_extraidos=sum(counts.values()),
                titulos_unicos=sum(v == 1 for v in counts.values()),
                etiquetas_en_colision=sum(v > 1 for v in counts.values()),
                nodos_en_colision=sum(v for v in counts.values() if v > 1),
                construccion_mediana_ms=round(median(times), 4),
                construccion_max_ms=round(max(times), 4), lookup_medio_us=round((perf_counter_ns()-start)/loops/1000, 4),
                consultas_microbenchmark=loops, coincidencias_unicas_microbenchmark=hits)
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('db', type=Path)
    parser.add_argument('--repeticiones', type=int, default=9)
    args = parser.parse_args()
    print(json.dumps(audit(args.db, args.repeticiones), indent=2, ensure_ascii=False))
