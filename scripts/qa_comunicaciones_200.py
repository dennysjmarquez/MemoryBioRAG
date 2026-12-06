"""QA en sombra, adaptado del piloto externo v4 (sin tocar producción)."""
import argparse, hashlib, tempfile
from pathlib import Path
from unittest.mock import patch
import networkx as nx
import json, os, random, re, shutil, sqlite3, sys, time
from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.memory_store import SQLiteMemoryBioRAG
from core.memory.consolidation import _auto_generar_co_ocurrencia
from core.memory.anchor_c2 import _load
from core.sinapsis import _vecinos_comunes, _dimensiones_comunes
import core.neurona_asociativa as NA
p = argparse.ArgumentParser(description="Contraste en sombra; una copia por episodio")
p.add_argument("--snapshot", type=Path, required=True)
p.add_argument("--out", type=Path, required=True)
p.add_argument("--n", type=int, default=100, help="raíces por fase")
p.add_argument("--freeze-only", action="store_true")
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
SNAP = args.snapshot.resolve()
work = tempfile.TemporaryDirectory(prefix="qa-comunicaciones-")
TMP = Path(work.name)
RUN = TMP / "run.db"
MAN = set(_load()[0].MANUALES)
ro = sqlite3.connect(f"file:{SNAP}?mode=ro", uri=True)
mem = ro.execute("SELECT concepto, COALESCE(contenido,'') FROM largo_plazo WHERE estado='activo'").fetchall(); txt = dict(mem)
tok = {c: set(re.findall(r"\w{4,}", t.lower())) for c, t in mem}; df = Counter(t for c in txt for t in tok[c])
rare = lambda c: sorted([t for t in tok[c] if df[t] <= 4], key=lambda t: (-len(t), t))[:6]
edges = {(a, b): t for a, b, t in ro.execute("SELECT origen,destino,tipo FROM sinapsis")}
linked = lambda a, b: (a, b) in edges or (b, a) in edges
rnd = random.Random(2711)
def limpia():
    for f in os.listdir(TMP):
        if f.startswith("run.db"): p = TMP / f; shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
def top5(S, r): return [a["concepto"] for a in S.obtener_asociaciones_enriquecidas([r], ancla_c3=True).get(r, [])]
def npool(c, a, b):
    return ro.execute("SELECT COUNT(*) FROM sinapsis x JOIN largo_plazo m ON m.concepto=CASE WHEN x.origen=? THEN x.destino ELSE x.origen END WHERE (x.origen=? OR x.destino=?) AND x.peso>=0.5 AND m.estado='activo' AND NOT ((x.origen=? AND x.destino=?) OR (x.origen=? AND x.destino=?))", (c, c, c, a, b, b, a)).fetchone()[0]

# ── selección: 24 saturadas + 24 escasas, sin repetir nodos ──
mp = [(a, b) for (a, b), t in edges.items() if t in MAN and a in txt and b in txt and a != b and len(rare(a)) >= 2 and len(rare(b)) >= 2]
rnd.shuffle(mp); usados, sat, esc = set(), [], []
for a, b in mp:
    if a in usados or b in usados: continue
    na, nb = npool(a, a, b), npool(b, a, b); R, T, nr = (a, b, na) if na >= nb else (b, a, nb)
    if nr >= 6 and len(sat) < 24: sat.append((R, T)); usados |= {R, T}
    elif 3 <= nr <= 5 and len(esc) < 24: esc.append((R, T)); usados |= {R, T}
    if len(sat) == 24 and len(esc) == 24: break
shutil.copy(SNAP, str(TMP / "sel.db")); S0 = SQLiteMemoryBioRAG(db_path=str(TMP / "sel.db")); c0 = S0.cursor
for a, b in sat + esc: c0.execute("DELETE FROM sinapsis WHERE (origen=? AND destino=?) OR (origen=? AND destino=?)", (a, b, b, a))
S0.conn.commit()
pt = lambda a, b: _vecinos_comunes(c0, a, b) > 0 or _dimensiones_comunes(c0, a, b) > 0
# Excluir todos los extremos elegidos por v4, incluso descartes posteriores.
pilot_used = set(usados)
for R, T in sat + esc:
    if not pt(R, T):
        continue
    ds = [d for d in txt if d not in pilot_used and not linked(R, d)
          and len(rare(d)) >= 2 and pt(R, d)]
    if ds:
        pilot_used.add(rnd.choice(ds))
G = nx.Graph()
for a, b in mp:
    if {a, b} & pilot_used:
        continue
    na, nb = npool(a, a, b), npool(b, a, b)
    root, target = (a, b) if na >= nb else (b, a)
    if max(na, nb) >= 6:
        G.add_edge(a, b, root=root, target=target)
matching = nx.max_weight_matching(G, maxcardinality=True)
pairs = sorted((G[a][b]["root"], G[a][b]["target"]) for a, b in matching)
rnd.shuffle(pairs)
ends = pilot_used | {x for pair in pairs for x in pair}
casos = []
for R,T in pairs:
    ds = [d for d in txt if d not in ends and d not in pilot_used and not linked(R,d)
          and len(rare(d)) >= 2 and
          pt(R,d)]
    if ds:
        D = rnd.choice(ds)
        ends.add(D)
        casos.append(dict(estrato="saturada", R=R,T=T,D=D))
    if len(casos) == args.n * 2:
        break
print("pares disjuntos",len(pairs),"episodios con señuelo disjunto",len(casos),flush=True)
if len(casos) != args.n * 2:
    raise SystemExit("Muestra insuficiente: no se reutilizan nodos ni se relaja el diseño")
freeze = {"snapshot_sha256": hashlib.sha256(SNAP.read_bytes()).hexdigest(),
          "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          "seed": 2711, "clock": 1900000000, "dev": casos[:args.n], "confirm": casos[args.n:]}
frozen = args.out / "freeze.json"
serialized = json.dumps(freeze, ensure_ascii=False, indent=2)
if frozen.exists() and frozen.read_text() != serialized:
    raise SystemExit("El manifiesto existente no coincide")
frozen.write_text(serialized)
if args.freeze_only:
    raise SystemExit(0)
shutil.copy(SNAP, str(TMP / "cal.db")); Sc = SQLiteMemoryBioRAG(db_path=str(TMP / "cal.db")); fp = []
holdout = {frozenset((c["R"],c["T"])) for c in casos[args.n:]}
for pair in holdout:
    a,b = pair
    Sc.cursor.execute("DELETE FROM sinapsis WHERE (origen=? AND destino=?) OR (origen=? AND destino=?)", (a,b,b,a))
for (a_, b_), t in edges.items():
    if t in MAN and a_ in txt and b_ in txt and frozenset((a_,b_)) not in holdout:
        j = NA.Juez(Sc.cursor, a_); v = None if j.est is None else j.fuerza(b_)
        if v is not None: fp.append(v)
TAU = {"p25": sorted(fp)[int(.25 * (len(fp) - 1))], "p50": sorted(fp)[int(.50 * (len(fp) - 1))]}
print("tau", {k: round(v, 3) for k, v in TAU.items()}, flush=True)

ORIG = NA.Juez.peso; ESTADO = {}
def parchea(pol):
    def peso(self, destino, contenido=None, peso_mano=0.5):
        w = ORIG(self, destino, contenido, peso_mano)
        if w == peso_mano or pol in ("hist", "neurona"): return w
        S, base5 = ESTADO["S"], ESTADO["base5"]; f = self.fuerza(destino, contenido)
        if pol == "subumbral": return .449
        if pol in ("p25", "p50"): return w if (f is not None and f >= TAU[pol]) else peso_mano
        c1, c2 = self.concepto, destino
        S.conn.execute("SAVEPOINT cap")
        try:
            S.cursor.execute("INSERT OR REPLACE INTO sinapsis(origen,destino,peso,tipo,creado_en) VALUES (?,?,?,'co_ocurrencia',?)", (c1, c2, min(.9,w), time.time()))
            cabe = all(set(base5.get(e, [])) <= set(top5(S, e)) for e in (c1, c2))
        finally:
            S.conn.execute("ROLLBACK TO cap"); S.conn.execute("RELEASE cap")
        if cabe: return w
        return w if (pol == "hibrida" and f is not None and f >= TAU["p50"]) else peso_mano
    NA.Juez.peso = peso

def corre(pol, modo, tanda, *, mover=True):
    os.environ["BIORAG_NEURONA_ASOCIATIVA"] = "0" if pol == "hist" else "1"; parchea(pol)
    limpia(); shutil.copy(SNAP, RUN); raw = sqlite3.connect(RUN); k = -1000   # nodos del caso al frente (ruta real: LIMIT 200 sin ORDER BY)
    for c in tanda if mover else []:
        for n in (c["R"], c["T"], c["D"]): raw.execute("UPDATE largo_plazo SET rowid=? WHERE concepto=?", (k, n)); k += 1
    raw.commit(); raw.close()
    S = SQLiteMemoryBioRAG(db_path=str(RUN)); cur = S.cursor
    for c in tanda: cur.execute("DELETE FROM sinapsis WHERE (origen=? AND destino=?) OR (origen=? AND destino=?)", (c["R"], c["T"], c["T"], c["R"]))
    cur.execute("DELETE FROM comunicaciones"); i = 0
    for c in tanda:
        for X in (c["T"], c["D"]):
            m = " ".join(rare(c["R"]) + rare(X)) if modo == "clave" else txt[c["R"]][:160] + " " + txt[X][:160]
            cur.execute("INSERT INTO comunicaciones(origen,destino,contenido,timestamp) VALUES ('athena','artemis',?,?)", (m, 1900000000 - 10 + i)); i += 1
    S.conn.commit()
    class Base(dict):
        def get(self, key, default=None):
            if key not in self:
                self[key] = baseline(key)
            return self[key]
    # Independent pre-birth view for endpoints, cached only when tested.
    base = None
    if pol in ("capacidad", "hibrida"):
        base = SQLiteMemoryBioRAG(db_path=str(TMP / "base.db"))
        S.conn.backup(base.conn)
    def baseline(key):
        return top5(base, key)
    base5 = Base()
    ESTADO.update(S=S, base5=base5)
    antes = set(cur.execute("SELECT origen,destino FROM sinapsis")); r0 = tanda[0]["R"]
    with patch("time.time", return_value=1900000000):
        _auto_generar_co_ocurrencia(S, [(r0, txt[r0])])
    c = tanda[0]
    rows = S.obtener_asociaciones_enriquecidas([r0], ancla_c3=True).get(r0, [])
    served = [(x["concepto"], x["tipo_sinapsis"]) for x in rows]
    new = [(a,b,w) for a,b,w in cur.execute("SELECT origen,destino,peso FROM sinapsis WHERE tipo='co_ocurrencia'") if (a,b) not in antes]
    S.conn.close()
    if base is not None:
        base.conn.close()
    return dict(served=served, target=c["T"] in {n for n,_ in served},
                decoy=c["D"] in {n for n,_ in served}, born=len(new),
                eligible=sum(w >= .5 for _,_,w in new),
                target_born=any({a,b} == {r0,c["T"]} for a,b,_ in new))


def compare(cases, policies, name, mover=True):
    metrics = {m: {p: Counter() for p in policies} for m in ("clave", "recortes")}
    with (args.out / f"{name}.jsonl").open("w") as out:
        for i,c in enumerate(cases):
            for mode in metrics:
                hist = None
                for policy in policies:
                    row = corre(policy, mode, [c], mover=mover)
                    if hist is None:
                        hist = row
                    loss = sorted(set(hist["served"]) - set(row["served"]))
                    row.update(extra=loss, id=i, mode=mode, policy=policy)
                    out.write(json.dumps(row,ensure_ascii=False)+"\n")
                    acc = metrics[mode][policy]
                    acc.update(wins=int(row["target"] and not hist["target"]),
                               losses=int(hist["target"] and not row["target"]),
                               target=int(row["target"]), decoy=int(row["decoy"]),
                               extra=int(bool(loss)), manual=int(any(t in MAN for _,t in loss)),
                               born=row["born"], eligible=row["eligible"], target_born=int(row["target_born"]))
            out.flush()
            if (i+1)%10 == 0:
                print(name,i+1,flush=True)
    return metrics


from math import comb

def decide(dev):
    order = ("capacidad", "p25", "hibrida")
    viable = [p for p in order if all(not m[p]["manual"] and
              m[p]["decoy"] <= m["hist"]["decoy"] for m in dev.values())]
    return min(viable,key=lambda p: (-dev["clave"][p]["target"],dev["clave"][p]["extra"],dev["clave"][p]["decoy"],order.index(p))) if viable else None


dev = compare(casos[:args.n],("hist","neurona","capacidad","p25","hibrida","p50","subumbral"),"dev")
candidate = decide(dev)
summary = {"dev":dev,"candidate":candidate,"thresholds":TAU}
(args.out / "summary.json").write_text(json.dumps(summary,indent=2))
if candidate:
    conf = compare(casos[args.n:],("hist",candidate),"confirm")
    summary["confirm"] = conf
    w,l = (conf["clave"][candidate][k] for k in ("wins","losses"))
    summary["mcnemar_two_sided"] = min(1,2*sum(comb(w+l,i) for i in range(min(w,l)+1))/2**(w+l))
summary["orden_original"] = compare(casos[:args.n],("hist",candidate) if candidate else ("hist",),"orden_original",mover=False)
(args.out / "summary.json").write_text(json.dumps(summary,indent=2))
