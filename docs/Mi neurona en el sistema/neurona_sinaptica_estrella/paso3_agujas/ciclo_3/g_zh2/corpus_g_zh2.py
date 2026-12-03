"""Ciclo 3b (PROTOCOLO_CICLO_3.md §13): corpus G_zh2, suplemento de potencia solo para zh.

Fuentes: las mismas dos de G_nueva zh, fijadas por commit y leídas con el MISMO código auditado
(`g_nueva/corpus_g_nueva.py`: `candidatos("zh")`, `fragmentos`):
  - Ac-heron/luxun (`b859e50…`, 全集): párrafos reales (sangría «　　»), notas editoriales fuera;
  - BushJiang/LuXunWorks (`e5670a2…`, 7 libros tardíos que Ac-heron no tiene): la fuente NO conserva párrafos
    (una fila = una frase, sin saltos de línea ni sangrías); la unidad más cercana es la secuencia de frases
    completas consecutivas del mismo ensayo.
Documentos candidatos: los de esas fuentes que no están en E ∪ V ∪ G vieja (corpus del Paso 3) ni en G_nueva zh
(317 ensayos).

Recuerdos (`recuerdos_zh2`, mismo algoritmo que `capa_V/corpus_v.recuerdos_de` con otros límites):
unidades consecutivas (párrafos en Ac-heron; frases en LuXunWorks) se acumulan, sin cortarlas, hasta llegar a
MIN_ZH2 = 160 caracteres; nunca más de MAX_ZH2 = 350 (una unidad más larga que MAX se parte por fin de frase;
si una sola frase pasa de MAX se recorta, y se cuenta en el manifiesto). Como mucho POR_DOC = 8 por documento.

Selección: candidatos ordenados y barajados con la semilla «2711|gzh2|zh»; de cada documento, sus primeros POR_DOC
recuerdos; el documento entero se descarta si algún fragmento normalizado (≥ 12 letras/dígitos) ya está en
E ∪ V ∪ G vieja ∪ G_nueva zh o en otro documento de G_zh2. Para en N_ZH2 = 400.

Controles (assert): N = 400; doc_id, rid y fragmentos disjuntos de E ∪ V ∪ G vieja ∪ G_nueva; 0 fragmentos
compartidos entre documentos de G_zh2; POR_DOC; MIN/MAX; docs con ≥ 2 recuerdos ≥ 50; mediana de largo en
[180, 220].

Salidas:
  /tmp/capa_V/g_zh2/corpus_zh.json            corpus con la verdad (doc); se regenera, no se sube
  paquete_ciego/recuerdos_gn_zh2.jsonl        id opaco + contenido, barajado («2711|ciego_gzh2|zh»)
  manifiesto_g_zh2.json                       fuentes, conteos, excluidos y SHA-256

Uso: python corpus_g_zh2.py   (requiere /tmp/capa_V/corpus_zh.json de `capa_V/corpus_v.py` y
     /tmp/capa_V/g_nueva/corpus_zh.json de `g_nueva/corpus_g_nueva.py`, ambos iguales a sus manifiestos)
"""
import hashlib
import json
import os
import random
import sys
import unicodedata
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "g_nueva"))
import corpus_g_nueva as G  # noqa: E402

CV = G.CV
IDIOMA = "zh"
N_ZH2 = 400
MIN_ZH2 = 160
MAX_ZH2 = 350
POR_DOC = 8
DOCS_2_MIN = 50
MEDIANA = (180, 220)
SEMILLA = CV.SEMILLA
TMP = os.path.join(CV.TMP, "g_zh2")
PAQUETE = os.path.join(AQUI, "paquete_ciego", "recuerdos_gn_zh2.jsonl")
MANIFIESTO = os.path.join(AQUI, "manifiesto_g_zh2.json")
CORPUS_PASO3 = os.path.join(CV.TMP, "corpus_zh.json")
CORPUS_GN = os.path.join(G.TMP, "corpus_zh.json")
MANIFIESTO_GN = os.path.join(AQUI, "..", "g_nueva", "manifiesto_g_nueva.json")


def sha(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest()


def recuerdos_zh2(unidades):
    """`corpus_v.recuerdos_de` con lo = MIN_ZH2 y hi = MAX_ZH2 (copiado, sin tocar los globales de corpus_v).
    Devuelve [(texto, recortado)]: recortado = pasaba de MAX (una sola frase más larga que MAX) y se cortó."""
    lo, hi = MIN_ZH2, MAX_ZH2
    piezas = []
    for p in unidades:
        if len(p) <= hi:
            piezas.append(p)
            continue
        cur = ""
        for o in [x for x in CV._FIN.split(p) if x]:
            if cur and len(cur) + len(o) > hi:
                piezas.append(cur)
                cur = ""
            cur += o
        if cur:
            piezas.append(cur)
    out, cur = [], ""
    for p in piezas:
        if cur and len(cur) + len(p) > hi:
            if len(cur) >= lo:
                out.append(cur)
            cur = ""
        cur += p
        if len(cur) >= lo:
            out.append(cur)
            cur = ""
    if len(cur) >= lo:
        out.append(cur)
    return [(unicodedata.normalize("NFC", x[:hi]), len(x) > hi) for x in out]


def rid_de(doc, k):
    return IDIOMA + hashlib.sha256(("gzh2|%s|%d" % (doc, k)).encode()).hexdigest()[:8]


def main():
    # corpus previos: deben ser exactamente los fijados por el manifiesto de G_nueva (que fija también el del Paso 3)
    man_gn = json.load(open(MANIFIESTO_GN))["idiomas"][IDIOMA]
    assert sha(CORPUS_PASO3) == man_gn["sha_corpus_paso3"], "corpus del Paso 3 ≠ manifiesto (regenerar corpus_v.py)"
    assert sha(CORPUS_GN) == man_gn["sha_archivo_corpus"], "corpus de G_nueva zh ≠ manifiesto (regenerar)"
    previos = json.load(open(CORPUS_PASO3)) + json.load(open(CORPUS_GN))
    docs_previos = {r["doc"] for r in previos}
    rids_previos = {r["rid"] for r in previos}
    frag_previos = set().union(*(G.fragmentos(r["contenido"]) for r in previos))

    docs, fuentes, _extra = G.candidatos(IDIOMA)
    assert len({i for i, _p, _u in docs}) == len(docs), "doc_id repetido entre fuentes"
    cand = sorted([x for x in docs if x[0] not in docs_previos], key=lambda x: x[0])
    random.Random("%d|gzh2|%s" % (SEMILLA, IDIOMA)).shuffle(cand)
    out, frag_doc = [], {}
    excl = {"solapa_previos": [], "solapa_g_zh2": [], "sin_recuerdos": []}
    for doc_id, unidades, url in cand:
        rr = recuerdos_zh2(unidades)[:POR_DOC]
        rs = [t for t, _c in rr]
        if not rs:
            excl["sin_recuerdos"].append(doc_id)
            continue
        fr = set().union(*(G.fragmentos(r) for r in rs))
        if fr & frag_previos:
            excl["solapa_previos"].append(doc_id)
            continue
        if any(fr & f for f in frag_doc.values()):
            excl["solapa_g_zh2"].append(doc_id)
            continue
        frag_doc[doc_id] = fr
        for k, (r, c) in enumerate(rr):
            out.append({"doc": doc_id, "k": k, "part": "GZH2", "fuente": url, "contenido": r, "_recortado": c})
        if len(out) >= N_ZH2:
            break
    out = out[:N_ZH2]
    recortados = sum(1 for r in out if r.pop("_recortado"))
    for r in out:
        r["rid"] = rid_de(r["doc"], r["k"])

    # --- controles finales
    usados = sorted({r["doc"] for r in out})
    por_doc = Counter(r["doc"] for r in out)
    largos = sorted(len(r["contenido"]) for r in out)
    mediana = (largos[len(largos) // 2 - 1] + largos[len(largos) // 2]) / 2
    assert len(out) == N_ZH2, "solo %d recuerdos" % len(out)
    assert len({r["rid"] for r in out}) == len(out), "rid repetido dentro de G_zh2"
    assert not ({r["rid"] for r in out} & rids_previos), "rid de G_zh2 en E ∪ V ∪ G vieja ∪ G_nueva"
    assert not (set(usados) & docs_previos), "doc_id de G_zh2 en E ∪ V ∪ G vieja ∪ G_nueva"
    fr_doc = {d: set().union(*(G.fragmentos(r["contenido"]) for r in out if r["doc"] == d)) for d in usados}
    assert not set().union(*fr_doc.values()) & frag_previos, "fragmento compartido con E ∪ V ∪ G vieja ∪ G_nueva"
    for a in range(len(usados)):
        for b in range(a + 1, len(usados)):
            assert not fr_doc[usados[a]] & fr_doc[usados[b]], "fragmento compartido entre documentos de G_zh2"
    assert max(por_doc.values()) <= POR_DOC
    assert all(MIN_ZH2 <= len(r["contenido"]) <= MAX_ZH2 for r in out), "largo fuera de MIN–MAX"
    docs2 = sum(1 for v in por_doc.values() if v >= 2)
    assert docs2 >= DOCS_2_MIN, "solo %d documentos con ≥ 2 recuerdos" % docs2
    assert MEDIANA[0] <= mediana <= MEDIANA[1], "mediana de largo %s fuera de %s" % (mediana, MEDIANA)

    os.makedirs(TMP, exist_ok=True)
    ruta = os.path.join(TMP, "corpus_%s.json" % IDIOMA)
    json.dump(out, open(ruta, "w"), ensure_ascii=False)
    os.makedirs(os.path.dirname(PAQUETE), exist_ok=True)
    orden = sorted(out, key=lambda r: r["rid"])
    random.Random("%d|ciego_gzh2|%s" % (SEMILLA, IDIOMA)).shuffle(orden)
    with open(PAQUETE, "w", encoding="utf-8") as f:
        for r in orden:
            f.write(json.dumps({"id": r["rid"], "contenido": r["contenido"]}, ensure_ascii=False) + "\n")
    paq = [json.loads(x) for x in open(PAQUETE, encoding="utf-8")]
    assert sorted((p["id"], p["contenido"]) for p in paq) == sorted((r["rid"], r["contenido"]) for r in out)
    assert all(set(p) == {"id", "contenido"} for p in paq)

    fuente_de = {"luxun": "https://github.com/Ac-heron/luxun.git", "luxunworks": G.LUXUNWORKS[0]}
    man = {"ciclo": "3b", "idioma": IDIOMA, "N": N_ZH2, "min": MIN_ZH2, "max": MAX_ZH2, "por_doc": POR_DOC,
           "semilla": SEMILLA, "fragmento_min": G.FRAG_MIN, "fuentes": fuentes,
           "unidad": {"Ac-heron": "párrafo real (sangría)",
                      "LuXunWorks": "frase completa (la fuente no conserva párrafos); se agrupan frases consecutivas"},
           "documentos_candidatos": len(cand),
           "candidatos_por_fuente": dict(Counter(u for _i, _p, u in cand)),
           "excluidos": {k: len(v) for k, v in excl.items()}, "ids_excluidos": excl,
           "documentos_usados": len(usados), "recuerdos": len(out), "docs_con_2_o_mas": docs2,
           "recuerdos_por_fuente": dict(Counter(r["fuente"] for r in out)),
           "documentos_por_fuente": dict(Counter(fuente_de[d.split("/")[0]] for d in usados)),
           "largo_mediana": mediana, "largo_min_max": [largos[0], largos[-1]],
           "recortados_a_MAX": recortados,
           "controles": {"doc_id_disjunto": True, "rid_disjunto": True, "fragmentos_compartidos_previos": 0,
                         "fragmentos_compartidos_internos": 0, "previos": "E ∪ V ∪ G vieja (Paso 3) ∪ G_nueva zh",
                         "fragmentos_previos": len(frag_previos),
                         "fragmentos_g_zh2": len(set().union(*fr_doc.values()))},
           "huella": hashlib.sha256(json.dumps(out, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
           "sha_archivo_corpus": sha(ruta), "sha_paquete": sha(PAQUETE),
           "sha_corpus_paso3": sha(CORPUS_PASO3), "sha_corpus_g_nueva_zh": sha(CORPUS_GN),
           "sha_script": sha(os.path.abspath(__file__)),
           "sha_corpus_g_nueva_py": sha(os.path.join(AQUI, "..", "g_nueva", "corpus_g_nueva.py"))}
    json.dump(man, open(MANIFIESTO, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: man[k] for k in ("documentos_candidatos", "documentos_usados", "recuerdos", "docs_con_2_o_mas",
                                          "largo_mediana", "recortados_a_MAX", "excluidos", "recuerdos_por_fuente")},
                     ensure_ascii=False), flush=True)
    print("EXIT 0", flush=True)


if __name__ == "__main__":
    main()
