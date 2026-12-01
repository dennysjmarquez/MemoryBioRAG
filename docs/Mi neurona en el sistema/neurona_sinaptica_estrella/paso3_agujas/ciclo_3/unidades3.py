"""U3: unidades de texto del Ciclo 3, alineadas con H1 (PROTOCOLO_CICLO_3.md §3).

- Escrituras sin espacios (chino, japonés): exactamente las reglas de `core/cjk_unidades.py` (solo lectura):
  bigramas de cada corrida salvo los solo-hiragana ("hh"); una corrida de un único ideograma/katakana es unidad;
  una hiragana suelta no.
- El resto (latín, hangul, cirílico…): `cjk_unidades.sin_cjk`, NFKC + casefold, corte en todo carácter cuya
  categoría Unicode no empiece por L, M o N. Palabras completas, sin largo mínimo, sin raíces truncadas.
  Las palabras frecuentes no se quitan con listas: las apaga la rareza congelada (§4).

`unidades_lista` conserva repeticiones (para tf); `unidades` es el conjunto.
"""
import unicodedata

from core import cjk_unidades as CJK


def _cjk_lista(texto):
    out = []
    for run, tipos in CJK.corridas(texto):
        if len(run) == 1:
            if tipos != "h":
                out.append(run)
            continue
        for i in range(len(run) - 1):
            if tipos[i:i + 2] != "hh":
                out.append(run[i:i + 2])
    return out


def _resto_lista(texto):
    t = unicodedata.normalize("NFKC", CJK.sin_cjk(texto)).casefold()
    t = "".join(ch if unicodedata.category(ch)[0] in "LMN" else " " for ch in t)
    return t.split()


def unidades_lista(texto):
    texto = str(texto or "")
    return _resto_lista(texto) + _cjk_lista(texto)


def unidades(texto):
    return set(unidades_lista(texto))
