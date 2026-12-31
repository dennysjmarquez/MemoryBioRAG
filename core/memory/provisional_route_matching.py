"""Experimental CPU rule v3. Validate on a fresh independently authored set."""
import unicodedata

from core.memory.correction_routes import route_cues, words

# Interrogative openings and explicit conversational framing.
_INTERROGATIVES = {'cómo': 'como', 'cuál': 'cual', 'cuáles': 'cuales',
                   'qué': 'que', 'quién': 'quien', 'quiénes': 'quienes',
                   'cuándo': 'cuando', 'dónde': 'donde', 'cuánto': 'cuanto'}
_OPENERS = (('te', 'acuerdas', 'de'), ('recuerdas', 'que', 'paso'),
            ('me', 'acuerdo', 'de', 'que'), ('me', 'acuerdo', 'que'), ('recuerdas',))
_MARKERS = {'no', 'sin', 'nunca', 'jamas', 'jamás', 'otro', 'otra', 'excepto'}


def _tokens(query):
    tokens = words(unicodedata.normalize('NFC', query))
    if tokens:
        index = 1 if len(tokens) >= 2 and tokens[0] == 'por' else 0
        tokens[index] = _INTERROGATIVES.get(tokens[index], tokens[index])
    return tokens


# Preserve grammatical contrasts we explicitly recognize; this is not a morphology engine.
_PROTECTED = {'si', 'sí', 'el', 'él', 'tu', 'tú', 'mi', 'mí', 'se', 'sé',
              'de', 'dé', 'te', 'té', 'mas', 'más', 'aun', 'aún', 'solo', 'sólo'}
_ACUTES = str.maketrans('áéíóú', 'aeiou')


def _fold(token):
    return token if token in _PROTECTED or token in _MARKERS else token.translate(_ACUTES)


def _unframe(tokens):
    tokens = list(tokens)
    if tokens[:1] == ['oye']:
        tokens = tokens[1:]
    if len(tokens) >= 3 and tokens[0] == 'recuerdas' and tokens[1] in ('qué', 'que') and tokens[2] in ('pasó', 'paso'):
        tokens = tokens[3:]
    else:
        for opener in _OPENERS:
            if tuple(tokens[:len(opener)]) == opener:
                tokens = tokens[len(opener):]
                break
    if tokens:
        index = 1 if len(tokens) >= 2 and tokens[0] == 'por' else 0
        tokens[index] = _INTERROGATIVES.get(tokens[index], tokens[index])
    return tokens


def normalized(query):
    return ' '.join(map(_fold, _unframe(_tokens(query))))


def _cues(tokens):
    return {_fold(cue) for cue in route_cues(' '.join(_unframe(tokens)))}


def _different_explicit_accents(left, right):
    # Never conflate two explicitly accented forms (e.g. práctico/practicó).
    accents = {}
    for group in (left, right):
        for token in group:
            folded = _fold(token)
            if folded != token:
                prior = accents.setdefault(folded, token)
                if prior != token:
                    return True
    return False


def match_attempt(query, failed, successful):
    """Exact normalized wording or two-signal overlap; otherwise abstain."""
    qt, ft, st = map(_tokens, (query, failed, successful))
    qkey, fkey = normalized(query), normalized(failed)
    if (not qkey or set(qt) & _MARKERS != set(ft) & _MARKERS
            or _different_explicit_accents(qt, ft)):
        return None
    if qkey == fkey:
        return 'exacta'
    if _different_explicit_accents(qt, st):
        return None
    q, f, s = map(_cues, (qt, ft, st))
    if len(q & f) >= 2 and q & (s - f) and not q - (f | s):
        return 'dos_senales'
    return None
