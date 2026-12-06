"""Ciclo 3, paso 6: corpus G_nueva (350 recuerdos por idioma) y paquete para el escritor ciego.

Protocolo: ../PROTOCOLO_CICLO_3.md §10.1–10.2, con las condiciones de Dennys del 1-12. No toca el motor ni construye
ninguna base. Mismas reglas de recuerdo que `capa_V/corpus_v.py` (MIN, MAX, POR_DOC = 8; se importan de allí).

Fuentes (fijadas por commit; se verifican contra git antes de leer):
  es  UD_Spanish-AnCora `3ea1f74` (CC BY 4.0): documentos que el corpus del Paso 3 no usó.
  ja  aozorabunko_text `0984f7dc`, las mismas 3 tarjetas (dominio público): documentos no usados.
  zh  Ac-heron/luxun `b859e50` (dominio público): documentos no usados, MÁS 7 colecciones de BushJiang/LuXunWorks
      `e5670a2` (MIT; texto de Lu Xun, dominio público) que Ac-heron no tiene: 伪自由书, 准风月谈, 花边文学,
      南腔北调集, 且介亭杂文, 且介亭杂文二集, 且介亭杂文末编. El ensayo se reconstruye uniendo sus frases en orden
      (chunkN); se corta en la primera nota editorial (〔1〕 o 注释) y se quitan las llamadas 〔n〕, como en Ac-heron.
  en  Cinco colecciones de ensayos de G. K. Chesterton (†1936) en GITenberg (dominio público). Se quitan la cabecera
      y el pie de Project Gutenberg (incluida la línea «End of … Project Gutenberg …» y la nota del transcriptor), se
      descarta el índice (CONTENTS) y cada ensayo es un documento: los títulos del índice se buscan EN ORDEN como
      encabezados aislados del cuerpo; si falta uno, `assert`. Se quitan las notas al pie [Footnote n: …], las
      llamadas [n] y los guiones bajos de cursiva.

Selección: documentos candidatos ordenados por id y barajados con semilla "2711|gnueva|<idioma>"; de cada uno, sus
primeros POR_DOC recuerdos; se para al llegar a 350 (el último documento puede quedar parcial, como en corpus_v).

Controles (`assert`, con código ≠ 0 si fallan):
  - doc_id disjunto de los documentos del corpus del Paso 3 (E ∪ V ∪ G vieja);
  - solapamiento 0 de fragmentos normalizados de ≥ 12 caracteres con E ∪ V ∪ G vieja, y 0 entre documentos
    distintos de G_nueva. Fragmento = trozo entre signos de puntuación (cualquier categoría Unicode P*) o saltos de
    línea, en NFKC + casefold, conservando solo letras y números. Regla de exclusión fijada antes de construir: un
    documento candidato con algún fragmento ya visto (corpus viejo o G_nueva ya elegida) se descarta entero;
  - rid nuevo (idioma + 8 hex, como en el Paso 3) y disjunto de los rid del corpus del Paso 3;
  - cada recuerdo con MIN ≤ largo ≤ MAX; como mucho POR_DOC por documento; en: cada ensayo es un documento.

Uso:  python corpus_g_nueva.py
  → /tmp/capa_V/g_nueva/corpus_{es,en,zh,ja}.json (con la verdad: no se sube)
  → manifiesto_g_nueva.json, paquete_ciego/recuerdos_gn_{l}.jsonl (id opaco + contenido, barajado)
Requiere haber corrido antes `capa_V/corpus_v.py` (corpus del Paso 3 en /tmp/capa_V).
"""
import glob
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
CAPA_V = os.path.abspath(os.path.join(AQUI, "..", "..", "capa_V"))
sys.path.insert(0, CAPA_V)
import corpus_v as CV  # noqa: E402

N_GN = 350
TMP = os.path.join(CV.TMP, "g_nueva")
FUENTES = os.path.join(CV.TMP, "fuentes_gn")
PAQUETE = os.path.join(AQUI, "paquete_ciego")
MANIFIESTO = os.path.join(AQUI, "manifiesto_g_nueva.json")
FRAG_MIN = 12
IDIOMAS = ("es", "en", "zh", "ja")

CHESTERTON = (   # (repositorio GITenberg, commit, archivo)
    ("Tremendous-Trifles_8092", "9fab6acf593d663b8a2b0f30c422305d0baef8db", "8092-0.txt"),
    ("All-Things-Considered_11505", "49e0084595b175623d2e612d0b0a03202531ae83", "11505.txt"),
    ("Alarms-and-Discursions_9656", "479ec52a17eecc7f1c56f8b946205ee2f8676a93", "9656-0.txt"),
    ("A-Miscellany-of-Men_2015", "26bb94a2e17b738694591b388f0cc5b7f75591dc", "2015-0.txt"),
    ("The-Uses-of-Diversity-A-book-of-essays_60057", "2dce811a4ada909a72bf58fc334a9858650d1752", "60057-0.txt"),
)
LUXUNWORKS = ("https://github.com/BushJiang/LuXunWorks.git", "e5670a2167f524639f8c572b9094bb2780fd3543")
LIBROS_LXW = ("伪自由书", "准风月谈", "花边文学", "南腔北调集", "且介亭杂文", "且介亭杂文二集", "且介亭杂文末编")


# ================================================================== fuentes nuevas (verificadas contra git)
def traer_git(url, commit, nombre):
    d = os.path.join(FUENTES, nombre)
    if not os.path.isdir(os.path.join(d, ".git")):
        os.makedirs(FUENTES, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", url, d], check=True)
    if CV._git(d, "rev-parse", "HEAD").strip() != commit:
        subprocess.run(["git", "-C", d, "fetch", "-q", "--depth", "1", "origin", commit], check=True)
        subprocess.run(["git", "-C", d, "checkout", "-q", commit], check=True)
    assert CV._git(d, "rev-parse", "HEAD").strip() == commit, "%s: HEAD ≠ commit registrado" % nombre
    assert not CV._git(d, "status", "--porcelain", "-z", "--untracked-files=all").strip("\0"), \
        "%s: cambios locales o archivos ajenos" % nombre
    return d


def arbol(d):
    return CV._git(d, "rev-parse", "HEAD^{tree}").strip()


# ------------------------------------------------------------------ en: Chesterton
def _norm_titulo(s):
    s = re.sub(r"^\s*\d+\s*[:.]?\s*", "", s)               # «1: …», «29: …»
    s = re.sub(r"^\s*[IVXLC]+\.?\s+", "", s)                # «I  …», «XXIX. …»
    return "".join(ch for ch in unicodedata.normalize("NFKC", s).casefold() if ch.isalpha())


def _numeral(s):
    m = re.match(r"^\s*(\d+|[IVXLC]+)\s*[:.]?\s", s + " ")
    return m.group(1) if m else None


def leer_chesterton(d, archivo, repo):
    lineas = open(os.path.join(d, archivo), encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n")
    ini = next(i for i, x in enumerate(lineas) if x.startswith("*** START OF"))
    fin = next(i for i, x in enumerate(lineas) if re.match(r"^(\*\*\* END OF|End of (the )?Project Gutenberg)", x))
    nota = [i for i, x in enumerate(lineas) if x.startswith("Transcriber")]
    fin = min([fin] + [i for i in nota if i > ini])
    # índice: líneas no vacías tras CONTENTS hasta el primer tramo de ≥ 3 líneas en blanco
    c = next(i for i in range(ini, fin) if re.match(r"^\s*(CONTENTS|Contents):?\s*$", lineas[i]))
    titulos, i, blancos = [], c + 1, 0
    while i < fin:
        if not lineas[i].strip():
            blancos += 1
            if blancos >= 3 and titulos:
                break
        else:
            blancos = 0
            if not re.match(r"^\s*PAGE\s*$", lineas[i]):
                titulos.append(lineas[i].strip())
        i += 1
    cuerpo_ini = i
    # portadilla: si la ÚLTIMA entrada del índice es el título del libro, no es un ensayo (All Things Considered)
    libro = re.match(r"^\*\*\* START OF TH\w+ PROJECT GUTENBERG EBOOK (.*?) \*\*\*", lineas[ini]).group(1)
    portadilla = titulos and _norm_titulo(titulos[-1]) == _norm_titulo(libro)
    if portadilla:
        titulos.pop()
    aislada = lambda j: (lineas[j].strip() and len(lineas[j].strip()) <= 100 and not lineas[j - 1].strip()
                         and (j + 1 >= len(lineas) or not lineas[j + 1].strip()))
    # encabezado = línea aislada con el mismo título normalizado o, si índice y cuerpo traen numeral, el mismo
    # numeral (Tremendous Trifles: índice «XXI The Great Man», cuerpo «XXI. A Great Man»); se registran las diferencias
    pos, j, difieren = [], cuerpo_ini, []
    for t in titulos:
        nt, nu = _norm_titulo(t), _numeral(t)
        while j < fin and not (aislada(j) and (_norm_titulo(lineas[j]) == nt
                                                or (nu is not None and _numeral(lineas[j]) == nu))):
            j += 1
        assert j < fin, "%s: no se encontró el encabezado del ensayo %r" % (repo, t)
        if _norm_titulo(lineas[j]) != nt:
            difieren.append([t, lineas[j].strip()])
        pos.append(j)
        j += 1
    docs = []
    for k, (t, p) in enumerate(zip(titulos, pos)):
        hasta = pos[k + 1] if k + 1 < len(pos) else fin
        bloque = "\n".join(lineas[p + 1:hasta])
        pars = []
        for par in re.split(r"\n\s*\n", bloque):
            par = " ".join(x.strip() for x in par.split("\n") if x.strip())
            if not par or par.startswith("[Footnote"):
                continue
            par = re.sub(r"\[\d+\]", "", par).replace("_", "")
            par = re.sub(r"\s+", " ", par).strip()
            if len(par) >= 15:
                pars.append(par)
        assert pars, "%s: ensayo vacío %r" % (repo, t)
        docs.append(("chesterton/%s/%02d" % (repo, k + 1), pars, t))
    return docs, len(titulos), difieren


# ------------------------------------------------------------------ zh: LuXunWorks
def leer_luxunworks(d):
    filas = []
    for f in sorted(glob.glob(os.path.join(d, "data", "LuXunWorks.json_*.json")),
                    key=lambda x: int(re.search(r"_(\d+)\.json$", x).group(1))):
        filas += [r for r in json.load(open(f, encoding="utf-8")) if r["book"] in LIBROS_LXW]
    ensayos = {}
    for r in filas:
        m = re.match(r"^(.*)#chunk(\d+)$", r["id"])
        assert m and m.group(1) == "%s#%s" % (r["book"], r["title"]), r["id"]
        ensayos.setdefault(m.group(1), {})
        assert int(m.group(2)) not in ensayos[m.group(1)], "chunk repetido %s" % r["id"]
        ensayos[m.group(1)][int(m.group(2))] = r["chunk"].strip()
    docs = []
    for clave in sorted(ensayos):
        frases = [ensayos[clave][k] for k in sorted(ensayos[clave])]
        corte = next((i for i, x in enumerate(frases) if re.match(r"^\s*(注\s*释|〔1〕)", x)), len(frases))
        frases = [re.sub(r"〔\d+〕", "", x).strip() for x in frases[:corte]]
        frases = [x for x in frases if x]
        if frases:   # sin párrafos en la fuente: cada frase es una pieza (como AnCora); recuerdos_de las agrupa
            docs.append(("luxunworks/" + clave.replace("#", "/"), frases))
    return docs


# ================================================================== controles
def fragmentos(texto):
    t = unicodedata.normalize("NFKC", texto).casefold()
    out, cur = set(), []
    for ch in t + "\n":
        cat = unicodedata.category(ch)
        if cat[0] == "P" or ch in "\n\r":
            s = "".join(cur)
            if len(s) >= FRAG_MIN:
                out.add(s)
            cur = []
        elif cat[0] in "LN":
            cur.append(ch)
    return out


def rid_de(idioma, doc, k):
    return idioma + hashlib.sha256(("gnueva|%s|%d" % (doc, k)).encode()).hexdigest()[:8]


# ================================================================== construcción por idioma
def candidatos(idioma):
    fuentes, extra = [], {}
    if idioma in ("es", "ja", "zh"):
        d = CV.traer(idioma)
        docs = {"es": lambda: CV.leer_ud(d, False), "ja": lambda: CV.leer_aozora(d), "zh": lambda: CV.leer_luxun(d)}[idioma]()
        docs = [(i, ps, CV.REPOS[idioma][0]) for i, ps in docs]
        fuentes.append({"url": CV.REPOS[idioma][0], "commit": CV.REPOS[idioma][1], "subconjunto": CV.REPOS[idioma][2],
                        "huella_fuente": CV.huella_fuente(idioma, d), "licencia": CV.REPOS[idioma][3],
                        "documentos_leidos": len(docs)})
    else:
        docs = []
    if idioma == "zh":
        d = traer_git(LUXUNWORKS[0], LUXUNWORKS[1], "luxunworks")
        lx = leer_luxunworks(d)
        docs += [(i, ps, LUXUNWORKS[0]) for i, ps in lx]
        fuentes.append({"url": LUXUNWORKS[0], "commit": LUXUNWORKS[1], "libros": list(LIBROS_LXW),
                        "arbol_git": arbol(d), "licencia": "MIT (repositorio); texto de Lu Xun (†1936), dominio público",
                        "documentos_leidos": len(lx)})
    if idioma == "en":
        extra["ensayos_por_libro"] = {}
        for repo, commit, archivo in CHESTERTON:
            d = traer_git("https://github.com/GITenberg/%s.git" % repo, commit, repo)
            ds, n_tit, difieren = leer_chesterton(d, archivo, repo)
            assert len(ds) == n_tit and len({i for i, _p, _t in ds}) == len(ds), "%s: ensayos ≠ índice" % repo
            extra["ensayos_por_libro"][repo] = {"titulos_indice": n_tit, "ensayos": len(ds),
                                                "titulo_indice_distinto_del_cuerpo": difieren,
                                                "titulos": [t for _i, _p, t in ds]}
            docs += [(i, ps, "https://github.com/GITenberg/%s" % repo) for i, ps, _t in ds]
            fuentes.append({"url": "https://github.com/GITenberg/%s" % repo, "commit": commit, "archivo": archivo,
                            "arbol_git": arbol(d), "licencia": "dominio público (G. K. Chesterton, †1936; texto de "
                            "Project Gutenberg sin la cabecera, el pie ni la marca)", "documentos_leidos": len(ds)})
    return docs, fuentes, extra


def preparar(idioma):
    viejo = json.load(open(os.path.join(CV.TMP, "corpus_%s.json" % idioma)))
    docs_viejos = {r["doc"] for r in viejo}
    rids_viejos = {r["rid"] for r in viejo}
    frag_viejos = set().union(*(fragmentos(r["contenido"]) for r in viejo))
    docs, fuentes, extra = candidatos(idioma)
    assert len({i for i, _p, _f in docs}) == len(docs), "doc_id repetido entre fuentes"
    cand = sorted([x for x in docs if x[0] not in docs_viejos], key=lambda x: x[0])
    random.Random("%d|gnueva|%s" % (CV.SEMILLA, idioma)).shuffle(cand)
    out, frag_gn, excl = [], {}, {"solapa_corpus_paso3": [], "solapa_g_nueva": [], "sin_recuerdos": 0}
    for doc_id, pars, url in cand:
        rs = CV.recuerdos_de(pars, idioma)[:CV.POR_DOC]
        if not rs:
            excl["sin_recuerdos"] += 1
            continue
        fr = set().union(*(fragmentos(r) for r in rs))
        if fr & frag_viejos:
            excl["solapa_corpus_paso3"].append(doc_id)
            continue
        if any(fr & f for f in frag_gn.values()):
            excl["solapa_g_nueva"].append(doc_id)
            continue
        frag_gn[doc_id] = fr
        for k, r in enumerate(rs):
            out.append({"doc": doc_id, "k": k, "part": "GN", "fuente": url, "contenido": r})
        if len(out) >= N_GN:
            break
    out = out[:N_GN]
    for r in out:
        r["rid"] = rid_de(idioma, r["doc"], r["k"])
    # --- controles finales
    assert len(out) == N_GN, "%s: solo %d recuerdos" % (idioma, len(out))
    assert len({r["rid"] for r in out}) == len(out) and not ({r["rid"] for r in out} & rids_viejos), "rid repetido"
    assert not ({r["doc"] for r in out} & docs_viejos), "doc_id de G_nueva en el corpus del Paso 3"
    usados = sorted({r["doc"] for r in out})
    fr_doc = {d: set().union(*(fragmentos(r["contenido"]) for r in out if r["doc"] == d)) for d in usados}
    assert not set().union(*fr_doc.values()) & frag_viejos, "solapamiento con E ∪ V ∪ G vieja"
    for a in range(len(usados)):
        for b in range(a + 1, len(usados)):
            assert not fr_doc[usados[a]] & fr_doc[usados[b]], "solapamiento entre documentos de G_nueva"
    from collections import Counter
    por_doc = Counter(r["doc"] for r in out)
    assert max(por_doc.values()) <= CV.POR_DOC
    assert all(CV.MIN[idioma] <= len(r["contenido"]) <= CV.MAX[idioma] for r in out), "largo fuera de MIN–MAX"
    if idioma == "en":
        assert all(re.match(r"^chesterton/[^/]+/\d\d$", d) for d in usados), "en: doc que no es un ensayo"
    os.makedirs(TMP, exist_ok=True)
    ruta = os.path.join(TMP, "corpus_%s.json" % idioma)
    json.dump(out, open(ruta, "w"), ensure_ascii=False)
    # --- paquete ciego: id opaco + contenido, barajado (sin documento, fuente ni orden)
    os.makedirs(PAQUETE, exist_ok=True)
    orden = sorted(out, key=lambda r: r["rid"])
    random.Random("%d|ciego_gn|%s" % (CV.SEMILLA, idioma)).shuffle(orden)
    paq = os.path.join(PAQUETE, "recuerdos_gn_%s.jsonl" % idioma)
    with open(paq, "w", encoding="utf-8") as f:
        for r in orden:
            f.write(json.dumps({"id": r["rid"], "contenido": r["contenido"]}, ensure_ascii=False) + "\n")
    largos = sorted(len(r["contenido"]) for r in out)
    return {"fuentes": fuentes, **extra, "documentos_candidatos": len(cand),
            "excluidos": {"solapa_corpus_paso3": len(excl["solapa_corpus_paso3"]),
                          "solapa_g_nueva": len(excl["solapa_g_nueva"]), "sin_recuerdos": excl["sin_recuerdos"],
                          "ids_solapa_corpus_paso3": excl["solapa_corpus_paso3"],
                          "ids_solapa_g_nueva": excl["solapa_g_nueva"]},
            "documentos_usados": len(usados), "recuerdos": len(out),
            "docs_con_2_o_mas": sum(1 for v in por_doc.values() if v >= 2),
            "recuerdos_por_fuente": dict(Counter(r["fuente"] for r in out)),
            "largo_mediana": largos[len(largos) // 2],
            "controles": {"doc_id_disjunto": True, "rid_disjunto": True, "solapamiento_paso3": 0,
                          "solapamiento_interno": 0, "fragmentos_g_nueva": len(set().union(*fr_doc.values())),
                          "fragmentos_paso3": len(frag_viejos)},
            "huella": hashlib.sha256(json.dumps(out, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
            "sha_archivo_corpus": CV.hashlib.sha256(open(ruta, "rb").read()).hexdigest(),
            "sha_paquete": hashlib.sha256(open(paq, "rb").read()).hexdigest(),
            "sha_corpus_paso3": hashlib.sha256(open(os.path.join(CV.TMP, "corpus_%s.json" % idioma), "rb").read()).hexdigest()}


def main():
    man = {"N": N_GN, "por_doc": CV.POR_DOC, "semilla": CV.SEMILLA, "min": CV.MIN, "max": CV.MAX,
           "fragmento_min": FRAG_MIN, "particion": "GN (todo G_nueva)",
           "sha_script": hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest(), "idiomas": {}}
    for idioma in IDIOMAS:
        man["idiomas"][idioma] = preparar(idioma)
        m = man["idiomas"][idioma]
        print(idioma, json.dumps({k: m[k] for k in ("documentos_candidatos", "documentos_usados", "recuerdos",
                                                     "docs_con_2_o_mas", "largo_mediana", "recuerdos_por_fuente")},
                                 ensure_ascii=False), "excluidos:", {k: v for k, v in m["excluidos"].items()
                                                                     if not k.startswith("ids")}, flush=True)
    json.dump(man, open(MANIFIESTO, "w"), ensure_ascii=False, indent=1)
    print("EXIT 0")


if __name__ == "__main__":
    main()
