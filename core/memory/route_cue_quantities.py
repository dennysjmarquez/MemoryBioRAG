"""Exact, local duration equivalence for route candidates (not search scoring)."""
import re

_NUMBERS = dict(zip('un uno una dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince'.split(),
                    (1, 1, 1, *range(2, 16))))
_UNITS = {'dia': 1, 'dias': 1, 'día': 1, 'días': 1, 'semana': 7, 'semanas': 7}
_DURATION = re.compile(r'(?<!\w)([0-9]{1,3}|' + '|'.join(_NUMBERS) + r')\s+(' + '|'.join(_UNITS) + r')(?!\w)', re.IGNORECASE)


def durations(text):
    """Yield literal durations and exact days. No fuzzy matching or calendar months."""
    for match in _DURATION.finditer(text):
        number, unit = (s.casefold() for s in match.groups())
        amount = int(number) if number.isascii() and number.isdecimal() else _NUMBERS[number]
        if amount:
            yield match.group(), amount * _UNITS[unit]


def exact_duration_links(question, declared):
    """Preserve duration only; callers must still verify scope and conflicts."""
    old = set(durations(declared))
    return sorted({(original, anchor, days) for original, days in durations(question)
                   for anchor, known_days in old if known_days == days and original.casefold() != anchor.casefold()})
