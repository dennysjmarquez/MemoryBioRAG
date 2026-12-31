"""Check what existing CJK retrieval units preserve and what they cannot prove."""
import json

from core.memory.c3_units import unidades


def run():
    pairs = {
        'zh': ('等候室', '找等候室的两周项目', '不是等候室的两周项目', '找装卸区的两周项目'),
        'ja': ('待合室', '待合室の二週間の案件を探して', '待合室ではない二週間の案件を探して',
               '荷捌場の二週間の案件を探して'),
    }
    report = {}
    for language, (anchor, affirmative, negated, other) in pairs.items():
        anchor_units = unidades(anchor)
        report[language] = {name: bool(anchor_units and anchor_units <= unidades(turn))
                            for name, turn in (('afirmacion', affirmative), ('negacion', negated),
                                               ('otra_entidad', other))}
    return report


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True))
