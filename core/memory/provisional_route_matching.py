"""Experimental CPU rule v2. Validate on a fresh independently authored set."""
import unicodedata

from core.memory.correction_routes import route_cues, words

# Only question openings. Do not fold names, verb tense, sí/si, ñ or arbitrary vowels.
_INTERROGATIVES = {'cómo': 'como', 'cuál': 'cual', 'cuáles': 'cuales',
                   'qué': 'que', 'quién': 'quien', 'quiénes': 'quienes',
                   'cuándo': 'cuando', 'dónde': 'donde', 'cuánto': 'cuanto'}
_OPENERS = (('te', 'acuerdas', 'de'), ('recuerdas', 'que', 'paso'),
            ('recuerdas',), ('oye',))
_MARKERS = {'no', 'sin', 'nunca', 'jamas', 'jamás', 'otro', 'otra', 'excepto'}


def _tokens(query):
    tokens = words(unicodedata.normalize('NFC', query))
    if tokens:
        index = 1 if len(tokens) >= 2 and tokens[0] == 'por' else 0
        tokens[index] = _INTERROGATIVES.get(tokens[index], tokens[index])
    return tokens


def normalized(query):
    return ' '.join(_tokens(query))


def _cues(tokens):
    # Only peel explicit conversational framing at the front, never content words
    # in the middle, and never strip a negation or an exclusion marker.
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
        tokens[0] = _INTERROGATIVES.get(tokens[0], tokens[0])
    return route_cues(' '.join(tokens))


def match_attempt(query, failed, successful):
    """Exact normalized wording or two-signal overlap; otherwise abstain."""
    qt, ft, st = map(_tokens, (query, failed, successful))
    if not qt:
        return None
    if qt == ft:
        return 'exacta'
    if set(qt) & _MARKERS != set(ft) & _MARKERS:
        return None
    q, f, s = map(_cues, (qt, ft, st))
    if len(q & f) >= 2 and q & (s - f) and not q - (f | s):
        return 'dos_senales'
    return None
