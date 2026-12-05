"""Selector de laboratorio: una pista opcional, sin alterar el top-5."""
import re
import unicodedata


def words(text):
    text = unicodedata.normalize('NFKD', text.casefold())
    return set(re.findall(r'[^\W\d_]{4,}', ''.join(
        ch for ch in text if not unicodedata.combining(ch))))


def reserve_followups(query, top, overflow, resolve, *, limit=2):
    """Reserve up to two distinct terms; admit only a unique better match.

    Inputs are hypothesis summaries, not evidence. `overflow` is a local
    candidate pool from the same root, not a corpus scan. Return terms only;
    caller still has to retrieve and independently verify the fragment.
    """
    if limit not in (0, 1, 2):
        raise ValueError("El presupuesto es de cero a dos seguimientos")
    if not limit:
        return []
    baseline = {}
    for neighbor in top:
        term = resolve(neighbor)
        if term and term.casefold() not in baseline:
            baseline[term.casefold()] = (term, neighbor)
    baseline = list(baseline.values())[:limit]
    q = words(query)

    def score(neighbor):
        return len(q & words(neighbor['resumen']))

    seen = {n['concepto'] for n in top}
    used = {term.casefold() for term, _ in baseline}
    pool = []
    for n in overflow:
        if n['concepto'] in seen:
            continue
        seen.add(n['concepto'])
        term = resolve(n)
        if term and term.casefold() not in used and score(n) > 0:
            pool.append((score(n), term))
    pool.sort(key=lambda item: -item[0])
    output = [term for term, _ in baseline]
    if not pool or (len(pool) > 1 and pool[0][0] == pool[1][0]):
        return output
    strength, term = pool[0]
    if len(output) < limit:
        output.append(term)
    elif strength > score(baseline[-1][1]):
        output[-1] = term
    return output
