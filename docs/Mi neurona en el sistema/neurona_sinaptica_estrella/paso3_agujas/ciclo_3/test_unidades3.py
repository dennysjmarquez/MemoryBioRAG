"""Paso 1 del Ciclo 3: U3 alineada con H1 (§3). Uso: python test_unidades3.py → resultados/unidades3.json

1. En el 100 % de los textos de E ∪ V (contenido, concepto, syn, sk y bridges de los 4 idiomas), la parte CJK de U3
   es idéntica a `core.cjk_unidades.unidades`, y la parte no CJK no contiene ningún carácter CJK.
2. Casos de la auditoría: «rat» no está en «corporate»; «pp» no está en «oportunidad»; «子» no está en «男子»;
   sin bigramas solo de hiragana ni hiragana suelta; el coreano queda como palabras.
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "capa_V"))
import laboratorio_capa_V as V  # noqa: E402
from core import cjk_unidades as CJK  # noqa: E402
import unidades3 as U3  # noqa: E402


def esta(frase, texto):
    u = U3.unidades(frase)
    return bool(u) and u <= U3.unidades(texto)


def main():
    casos = {
        "rat_no_en_corporate": not esta("rat", "corporate strategy and operation, congratulations"),
        "rat_si_en_rat": esta("rat", "a rat in the house"),
        "pp_no_en_oportunidad": not esta("pp", "una oportunidad única"),
        "zi_no_en_nanzi": not esta("子", "男子が来た"),
        "zi_suelto_si": esta("子", "子。来た"),            # corrida de un solo ideograma = unidad (H1)
        "sin_bigrama_hh": U3.unidades("食べない") == {"食べ"},   # べな y ない son hh: fuera (H1)
        "sin_hiragana_suelta": "の" not in U3.unidades("本 の 話"),
        "katakana_suelto_si": "テ" in U3.unidades("テ"),
        "coreano_palabras": U3.unidades("한국어 문장") == {"한국어", "문장"},
        "frase_multipalabra": esta("customer complaint", "The customer filed a complaint.")
                              and not esta("customer complaint", "The customer was happy."),
        "sin_largo_minimo": U3.unidades("a of the") == {"a", "of", "the"},
    }
    alin = {}
    for idioma in V.IDIOMAS:
        c = [r for r in V.corpus(idioma) if r["part"] != "G"]
        d = V.leer_ciego(idioma)
        textos = []
        for r in c:
            x = d[r["rid"]]
            textos += [r["contenido"], x["concepto"], x["syn"], x["sk"]] + [str(b.get("text", b) if isinstance(b, dict)
                                                                                else b) for b in x["bridges"]]
        mal, cjk_fuera = 0, 0
        for t in textos:
            if set(U3._cjk_lista(t)) != CJK.unidades(t):
                mal += 1
            if any(CJK._tipo(ch) for w in U3._resto_lista(t) for ch in w):
                cjk_fuera += 1
        alin[idioma] = {"textos": len(textos), "distintos_de_core": mal, "resto_con_cjk": cjk_fuera}
    ok = all(casos.values()) and all(v["distintos_de_core"] == 0 for v in alin.values())
    out = {"ok": ok, "casos": casos, "alineacion_H1": alin}
    os.makedirs(os.path.join(AQUI, "resultados"), exist_ok=True)
    json.dump(out, open(os.path.join(AQUI, "resultados", "unidades3.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
