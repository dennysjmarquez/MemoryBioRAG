"""Paso 4, Fase 4A.1 (PROTOCOLO_PASO4.md §2): reconstruye los mundos W y D y prueba que son EXACTAMENTE los del
Ciclo 3. No modifica nada de `paso3_agujas/` (sellado): importa sus módulos y lanza sus procesos hijo tal cual, con
rutas propias en /tmp/paso4/ (W/<l>/V.db y D/control_<l>/V.db). El informe va a `paso4_neurona/resultados/mundo_{W,D}_<idioma>.json`.

  W <l>  base final del Ciclo 3: E ∪ V ∪ G_nueva (es, en, ja) o E ∪ V ∪ G_zh2 (zh), construida por
         `prueba_final.hijo` / `prueba_zh2.hijo`. Exige:
           1. huellas actuales == `huellas` del resultado guardado (final_g_nueva_<l>.json / final_g_zh2_zh.json);
           2. corpus de G_nueva / G_zh2 == manifiesto subido;
           3. verificación de la base (conjunto exacto de conceptos, sin Guardia vieja) == la guardada;
           4. el criterio de la prueba final, recalculado sobre la base reconstruida con los pesos congelados
              (listas primaria y ampliada, nodo por nodo) == el guardado.
  D <l>  base de control E ∪ V (`prueba_sellada.base(l, "control")`, que ya exige huellas == las publicadas y
         verifica el conjunto exacto). Exige además:
           1. huellas == `huellas_bases_control[l]` de `pesos_congelados_ciclo3.json` (todas las claves);
           2. nodos de la lista E ∪ V del entrenamiento congelado en este idioma == `modelo.nodos_por_idioma[l]`;
           3. MRR@5 del piso real (nodos E→V y V→E) == `e_v.json` MRR5_piso[l].

Cualquier diferencia: AssertionError, código ≠ 0, sin informe.
"""
import json
import os
import shutil
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
CICLO3 = os.path.abspath(os.path.join(AQUI, "..", "paso3_agujas", "ciclo_3"))
sys.path.insert(0, CICLO3)
sys.path.insert(0, os.path.join(CICLO3, "g_zh2"))
import prueba_final as P  # noqa: E402
import prueba_zh2 as Z  # noqa: E402

C, V, L = P.C, P.V, P.L
RES = os.path.join(AQUI, "resultados")
# §2.1: las bases del Paso 4 se escriben solo en /tmp/paso4/. Se cambian las variables de módulo en memoria (los
# archivos sellados no se tocan); los hijos reciben la ruta destino como argumento. Lo único que los hijos sellados
# siguen escribiendo en /tmp/capa_V es efímero y derivado: HOME por proceso (`home/…`) y el corpus id+contenido del
# paquete G_zh2 (`g_zh2_ciego/`).
TMP4 = "/tmp/paso4"
P.TMP_FINAL = os.path.join(TMP4, "W")
Z.TMP_FINAL = os.path.join(TMP4, "W")
C.PS.TMP = os.path.join(TMP4, "D")
assert P.PS is C.PS and Z.P is P and not P.SECO and not Z.SECO
sha = P.sha
TOL = 1e-12   # solo para floats sin redondear (piso/modelo por nodo): entre máquinas difieren ≤ 1,4e-16


# ================================================================== rutas y partición (también las usa el examen)
def ruta_W(idioma):
    return os.path.join(Z.TMP_FINAL if idioma == "zh" else P.TMP_FINAL, idioma, "V.db")


def ruta_D(idioma):
    return C.ruta_base(idioma)


def guardado_W(idioma):
    f = "final_g_zh2_zh.json" if idioma == "zh" else "final_g_nueva_%s.json" % idioma
    return json.load(open(os.path.join(CICLO3, "resultados", f)))


def huellas_W(idioma):
    if idioma != "zh":
        return P.huellas_final(idioma)
    h = V.huellas_actuales("zh", "ciego")
    h.update({"sha_paquete_zh2": sha(Z.PAQUETE), "sha_ciego_zh2": sha(Z.CIEGO),
              "sha_prueba_zh2": sha(os.path.join(CICLO3, "g_zh2", "prueba_zh2.py")), "modo": "final_zh2",
              "seco": False})
    return h


def corpus_nuevo(idioma):
    """Corpus con verdad de la partición nueva del Ciclo 3 (G_nueva o G_zh2), verificado contra su manifiesto."""
    if idioma == "zh":
        Z.paquete_verificado()
        g = json.load(open(Z.CORPUS_ZH2))
        assert sorted((r["rid"], r["contenido"]) for r in g) == sorted((p["id"], p["contenido"]) for p in Z.paquete())
        return g, "GZH2"
    return P.corpus_gn_verificado(idioma), "GN"


def parte_mundo(idioma, mundo, claves):
    """concepto → {part (S|EV como en el Ciclo 3), origen (E|V|GN|GZH2), doc, idioma, rid}.
    La verdad (doc) solo se usa para verificar, para las particiones h(doc) y para J2: nunca como rasgo."""
    crudo = {r["rid"]: r for r in P.CORPUS_ORIGINAL(idioma)}
    nuevo = {}
    if mundo == "W":
        g, et = corpus_nuevo(idioma)
        nuevo = {r["rid"]: dict(r, part=et) for r in g}
        assert not set(nuevo) & set(crudo)
    out = {}
    for rid, cl in claves.items():
        r = nuevo.get(rid) or crudo[rid]
        assert r["part"] in (("E", "V", "GN", "GZH2") if mundo == "W" else ("E", "V")), (rid, r["part"])
        out[cl] = {"part": "S" if r["part"] in ("GN", "GZH2") else "EV", "origen": r["part"], "doc": r["doc"],
                   "idioma": idioma, "rid": rid}
    return out


def _filas_iguales(a, b):
    """Igualdad nodo por nodo: claves/strings/enteros exactos; floats de piso/modelo con TOL."""
    if len(a) != len(b):
        return False, None
    dmax = 0.0
    for x, y in zip(a, b):
        if {k: v for k, v in x.items() if k not in ("piso", "modelo")} != \
                {k: v for k, v in y.items() if k not in ("piso", "modelo")}:
            return False, None
        for k in ("piso", "modelo"):
            dmax = max([dmax] + [abs(u - w) for u, w in zip(x[k], y[k])])
    return dmax <= TOL, dmax


# ================================================================== W
def cmd_W(idioma):
    t0 = time.time()
    g = guardado_W(idioma)
    h = huellas_W(idioma)
    dif = sorted(k for k in set(h) | set(g["huellas"]) if h.get(k) != g["huellas"].get(k))
    assert not dif, "huellas actuales ≠ las del resultado guardado: %s" % dif
    gnew, _ = corpus_nuevo(idioma)
    ruta = ruta_W(idioma)
    d = os.path.dirname(ruta)
    hecho = os.path.exists(ruta + ".info.json") and all(
        json.load(open(ruta + ".info.json")).get(k) == v for k, v in h.items())
    if not hecho:
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        if idioma == "zh":
            Z._run(["hijo", ruta, ruta + ".info.json"], {"CAPA_V_HUELLAS": json.dumps(h)})
        else:
            P._run(["hijo", idioma, ruta, ruta + ".info.json"], {"CAPA_V_HUELLAS": json.dumps(h)})
    t_c = round(time.time() - t0, 1)
    info = json.load(open(ruta + ".info.json"))
    assert all(info.get(k) == v for k, v in h.items()), "huellas de la base ≠ actuales"
    vb = (Z.verificar_zh2(ruta, "zh", "ciego", info["claves"]) if idioma == "zh"
          else P.verificar_final(ruta, idioma, "ciego", info["claves"]))
    assert vb["ok"] and vb == g["verificacion_base"], "verificación de la base ≠ la guardada: %s" % vb
    sin_t = lambda dd: {k: v for k, v in dd.items() if k != "claves" and not k.startswith("t_")}  # t_*: reloj real
    assert sin_t(info) == sin_t(g["info_construccion"]), "info de construcción ≠ la guardada"
    sha0 = sha(ruta)
    pz = json.load(open(P.PESOS))["modelo"]
    parte = parte_mundo(idioma, "W", info["claves"])
    rec, ar = C.leer3(ruta)
    assert set(parte) == set(rec)
    base = {idioma: (ruta, rec, {k: {"part": p["part"], "doc": p["doc"], "idioma": idioma} for k, p in parte.items()})}
    tab = C._tabla("EV")
    Dp, trp = P.datos(base, tab, {"S"}, {"S"})
    Da, tra = P.datos(base, tab, {"S"}, {"S", "EV"})
    fp, fa = P.evaluar_listas(Dp, pz), P.evaluar_listas(Da, pz)
    rp = json.loads(json.dumps({"truncadas_K_C": trp, **P.criterio(fp)}))
    ra = json.loads(json.dumps({"truncadas_K_C": tra, **P.criterio(fa)}))
    kp, ka = (("primaria_G_zh2", "ampliada_E_V_G_zh2") if idioma == "zh"
              else ("primaria_G_nueva", "ampliada_E_V_G_nueva"))
    ok_p, dp = _filas_iguales(json.loads(json.dumps(fp)), g["nodos_primaria"])
    chequeo = {"criterio_primaria_igual": rp == g[kp], "criterio_ampliada_igual": ra == g[ka],
               "nodos_primaria_iguales": ok_p, "max_dif_nodos_primaria": dp, "nodos_primaria": len(fp)}
    if "nodos_ampliada" in g:
        ok_a, da = _filas_iguales(json.loads(json.dumps(fa)), g["nodos_ampliada"])
        chequeo.update({"nodos_ampliada_iguales": ok_a, "max_dif_nodos_ampliada": da})
    assert all(v for k, v in chequeo.items() if k.endswith("igual") or k.endswith("iguales")), \
        "el criterio recalculado no reproduce el resultado guardado: %s" % chequeo
    assert sha(ruta) == sha0, "la verificación modificó la base"
    por_origen = {}
    for p in parte.values():
        por_origen[p["origen"]] = por_origen.get(p["origen"], 0) + 1
    out = {"mundo": "W", "idioma": idioma, "ruta": ruta, "huellas": h, "huellas_iguales_al_guardado": True,
           "verificacion_base": vb, "reproduce_resultado_guardado": chequeo, "sha_base": sha0,
           "recuerdos": len(rec), "recuerdos_por_origen": dict(sorted(por_origen.items())),
           "documentos_nuevos": len({r["doc"] for r in gnew}), "aristas_leidas": len(ar),
           "t_construccion_s": t_c, "t_total_s": round(time.time() - t0, 1)}
    os.makedirs(RES, exist_ok=True)
    json.dump(out, open(os.path.join(RES, "mundo_W_%s.json" % idioma), "w"), ensure_ascii=False, indent=1)
    print("W", idioma, "OK", json.dumps({k: out[k] for k in ("recuerdos", "recuerdos_por_origen", "t_total_s")}),
          flush=True)


# ================================================================== D
def cmd_D(idioma):
    t0 = time.time()
    B = C.PS.base(idioma, "control")
    todo = json.load(open(P.PESOS))
    assert B["huellas"] == todo["huellas_bases_control"][idioma], "huellas ≠ huellas_bases_control"
    ruta = ruta_D(idioma)
    sha0 = sha(ruta)
    rec, ar, parte, _h = C.cargar(idioma)
    pz = todo["modelo"]
    # 2. lista E ∪ V del entrenamiento congelado (raíces y vecinos de E ∪ V)
    pEV = {k: dict(p, part="EV") for k, p in parte.items()}
    DEV, _tr = P.datos({idioma: (ruta, rec, pEV)}, C._tabla("EV"), {"EV"}, {"EV"})
    n_ev = 0 if DEV is None else len(DEV.nodos)
    # 3. piso publicado: nodos V→V (E→V) + E→E (V→E), mismo orden que cmd_congelar
    pub = json.load(open(os.path.join(CICLO3, "resultados", "e_v.json")))
    pisos = []
    for raiz in ("V", "E"):
        pS = {k: dict(p, part="S" if p["part"] == raiz else "otro") for k, p in parte.items()}
        Dd, _ = P.datos({idioma: (ruta, rec, pS)}, C._tabla("E" if raiz == "V" else "V"), {"S"}, {"S"})
        pisos += [m[0] for m in C.evaluar(None, Dd, 0.0)] if Dd is not None else []
    piso = round(sum(pisos) / len(pisos), 6)
    chequeo = {"nodos_EV": n_ev, "nodos_EV_congelado": pz["nodos_por_idioma"].get(idioma, 0),
               "MRR5_piso": piso, "MRR5_piso_publicado": pub["MRR5_piso"][idioma], "nodos_piso": len(pisos)}
    assert n_ev == chequeo["nodos_EV_congelado"] and piso == chequeo["MRR5_piso_publicado"], \
        "D no reproduce lo publicado: %s" % chequeo
    assert sha(ruta) == sha0, "la lectura modificó la base"
    por_origen = {}
    for p in parte.values():
        por_origen[p["part"]] = por_origen.get(p["part"], 0) + 1
    out = {"mundo": "D", "idioma": idioma, "ruta": ruta, "huellas": B["huellas"],
           "huellas_iguales_a_bases_control": True, "verificacion_base": B["vb"], "reproduce_publicado": chequeo,
           "sha_base": sha0, "recuerdos": len(rec), "recuerdos_por_origen": dict(sorted(por_origen.items())),
           "aristas_leidas": len(ar), "t_construccion_s": B["t_construir_s"], "t_total_s": round(time.time() - t0, 1)}
    os.makedirs(RES, exist_ok=True)
    json.dump(out, open(os.path.join(RES, "mundo_D_%s.json" % idioma), "w"), ensure_ascii=False, indent=1)
    print("D", idioma, "OK", json.dumps({k: out[k] for k in ("recuerdos", "reproduce_publicado", "t_total_s")}),
          flush=True)


if __name__ == "__main__":
    {"W": cmd_W, "D": cmd_D}[sys.argv[1]](sys.argv[2])
