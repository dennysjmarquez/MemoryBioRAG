"""Paso 4, v1.2: comprueba que lo que no se repite sigue intacto tras el cambio del generador de pistas.

  1. Bases W y D: SHA-256 actual == el de `resultados/mundo_{W,D}_<l>.json`.
  2. `mundos.py` e `invariancia_p4.py`: huella == la registrada en `c31_c32_p4.json` y `c32_real_p4.json`.
  3. `examen_j1.py` cambió en v1.2 (solo `pistas_de` y `cmd_examen`). Las piezas que importa `invariancia_p4.py`
     (`RasgosMascara`, `indicadores`, `indicadores_recuerdo`) se comparan, por su código fuente (AST), con la versión
     cuya huella registran los JSON de invariancia (commit `e603923`, v1.1): deben ser idénticas.
Salida: resultados/huellas_v12.json; código ≠ 0 si algo no cuadra.
"""
import ast
import hashlib
import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(AQUI, "resultados")
COMMIT_V11 = "e603923"
USADAS_POR_INVARIANCIA = ("RasgosMascara", "indicadores", "indicadores_recuerdo")


def sha(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest()


def piezas(src):
    t = ast.parse(src)
    return {n.name: ast.get_source_segment(src, n) for n in t.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


def main():
    out = {"bases": {}, "invariancia": {}, "examen_j1": {}}
    for m in "WD":
        for l in ("es", "en", "zh", "ja"):
            d = json.load(open(os.path.join(RES, "mundo_%s_%s.json" % (m, l))))
            out["bases"]["%s_%s" % (m, l)] = sha(d["ruta"]) == d["sha_base"]
    rel = os.path.relpath(os.path.join(AQUI, "examen_j1.py"),
                          subprocess.run(["git", "-C", AQUI, "rev-parse", "--show-toplevel"], capture_output=True,
                                         text=True).stdout.strip())
    viejo = subprocess.run(["git", "-C", AQUI, "show", "%s:%s" % (COMMIT_V11, rel)], capture_output=True).stdout
    for fn in ("c31_c32_p4.json", "c32_real_p4.json"):
        h = json.load(open(os.path.join(RES, fn)))["huellas_codigo"]
        out["invariancia"][fn] = {f: sha(os.path.join(AQUI, f)) == v for f, v in h.items() if f != "examen_j1.py"}
        out["invariancia"][fn]["examen_j1.py_registrado_es_el_de_" + COMMIT_V11] = \
            hashlib.sha256(viejo).hexdigest() == h["examen_j1.py"]
    a, b = piezas(viejo.decode()), piezas(open(os.path.join(AQUI, "examen_j1.py")).read())
    out["examen_j1"] = {"usadas_por_invariancia_identicas": {k: a.get(k) == b.get(k) for k in USADAS_POR_INVARIANCIA},
                        "piezas_que_cambian_en_v12": sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))}
    out["ok"] = bool(all(out["bases"].values())
                     and all(v for x in out["invariancia"].values() for v in x.values())
                     and all(out["examen_j1"]["usadas_por_invariancia_identicas"].values()))
    json.dump(out, open(os.path.join(RES, "huellas_v12.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))
    if not out["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
