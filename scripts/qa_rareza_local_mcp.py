#!/usr/bin/env python3
"""Rareza local, extremo a extremo por el servidor MCP real (protocolo bc61893, §4.3). DEV, en sombra.

Para cada caso y cada brazo (A0 = C3 congelado, A1 = rareza local) se crea una base NUEVA e idéntica en un
temporal y se abre una sesión MCP propia (scripts/qa_stdio_server_rareza_local.py). Agente fijo:
  1. `recordar` con el contenido de la raíz, asociados=true;
  2. lee `asociaciones_enriquecidas` de la raíz (lo que entrega el MCP: orden de C3 + cortes de producción);
  3. sigue los vecinos visibles en orden, con hasta 2 `recordar` más (presupuesto total: 3), usando su resumen;
     (`recordar` exige sustantivos_clave: el agente pasa el token único del nombre del concepto que ve);
  4. la fuente queda verificada si el primer resultado de una de esas llamadas es el recuerdo de oro.
Se informa por separado: (a) oro presente en la entrega y su puesto; (b) fuente verificada dentro del presupuesto.
Cada sesión debe registrar ≥ 1 llamada al ordenador y 0 fallos; si no, el caso aborta (sin fallback silencioso).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import qa_rareza_local as Q  # noqa: E402
from evaluar_qa_intuicion_asociaciones_e1 import parse_tool_result  # noqa: E402

LANZADOR = ROOT / "scripts" / "qa_stdio_server_rareza_local.py"
BRAZOS = {"A0": "congelada", "A1": "local"}
PRESUPUESTO = 3


class Sesion:
    def __init__(self, db_path: Path, temp_root: Path, brazo: str, log: Path):
        self.db_path, self.temp_root, self.brazo, self.log = db_path.resolve(), temp_root.resolve(), brazo, log
        self.db_path.relative_to(self.temp_root)

    async def __aenter__(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        env = os.environ.copy()
        env.update({
            "BIORAG_PATH": str(self.db_path), "BIORAG_QA_TEMP_ROOT": str(self.temp_root),
            "BIORAG_DMN_ESTADO_PATH": str(self.temp_root / "dmn" / "estado.json"),
            "BIORAG_AUTOGUARDADO_HEURISTICO": "0", "BIORAG_MCP_AUTO_PARAFRASIS": "0", "BIORAG_MCP_AUTO_DIMS": "0",
            "BIORAG_NEURONA": "0", "BIORAG_NO_LOG": "0", "BIORAG_QA_RELOJ_FIJO": str(Q.RELOJ),
            "BIORAG_CANAL2_MODO": "ancla_c3", "BIORAG_QA_RAREZA": self.brazo, "BIORAG_QA_RAREZA_LOG": str(self.log),
        })
        (self.temp_root / "dmn").mkdir(parents=True, exist_ok=True)
        params = StdioServerParameters(command=sys.executable, args=[str(LANZADOR)], env=env, cwd=str(ROOT))
        self._stdio = stdio_client(params)
        r, w = await self._stdio.__aenter__()
        self._s = ClientSession(r, w)
        await self._s.__aenter__()
        await self._s.initialize()
        return self

    async def __aexit__(self, *exc):
        try:
            await self._s.__aexit__(*exc)
        finally:
            await self._stdio.__aexit__(*exc)

    async def call(self, name, args):
        return parse_tool_result(await self._s.call_tool(name, arguments=args))


def _token(concepto):
    """Token único del nombre del concepto (antes del sufijo _<idioma><hex8>); `recordar` exige sustantivos_clave."""
    return concepto.split("_", 1)[0]


def _contenido(caso, concepto):
    return next(f["contenido"] for f in caso["filas"] if f["concepto"] == concepto)


async def correr_caso(plantilla: Path, caso: dict, brazo: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="rl_mcp_") as tmp:
        tmp = Path(tmp)
        db_path, log = tmp / "caso.db", tmp / "ordenador.jsonl"
        shutil.copy(plantilla, db_path)
        con = sqlite3.connect(db_path)
        Q.poblar(con, caso)
        con.close()
        out = dict(id=caso["id"], escenario=caso["escenario"], idioma=caso["idioma"], brazo=brazo,
                   raiz_recuperada=False, entrega=[], puesto_oro=None, verificada=False, llamadas=0)
        async with Sesion(db_path, tmp, BRAZOS[brazo], log) as mcp:
            _raw, res = await mcp.call("recordar", {"query": _contenido(caso, caso["raiz"]),
                                                    "sustantivos_clave": _token(caso["raiz"]), "limite": 5,
                                                    "asociados": True, "context_window": 0, "deep": False})
            out["llamadas"] = 1
            item = next((r for r in res.get("resultados", []) if r.get("concepto") == caso["raiz"]), None)
            if item is not None:
                out["raiz_recuperada"] = True
                asoc = item.get("asociaciones_enriquecidas", [])
                out["entrega"] = [a["concepto"] for a in asoc]
                out["puesto_oro"] = Q.puesto(out["entrega"], caso["oro"])
                for a in asoc[:PRESUPUESTO - 1]:
                    _raw, r2 = await mcp.call("recordar", {"query": a.get("resumen") or _contenido(caso, a["concepto"]),
                                                           "sustantivos_clave": _token(a["concepto"]),
                                                           "limite": 3, "asociados": False, "context_window": 0,
                                                           "deep": False})
                    out["llamadas"] += 1
                    primero = (r2.get("resultados") or [{}])[0].get("concepto")
                    if primero == caso["oro"]:
                        out["verificada"] = True
                        break
        eventos = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
        out["ordenador"] = dict(llamadas=len(eventos), fallos=sum(not e["ok"] for e in eventos))
        if out["raiz_recuperada"] and (not eventos or out["ordenador"]["fallos"]):
            raise RuntimeError(f"Ordenador sin ejecutar o con fallos en {caso['id']}/{brazo}: {eventos[-1:]}")
    return out


def resumen(filas):
    out = {}
    for clave in ["todos"] + list(Q.ESCENARIOS) + [f"{e}/{l}" for e in Q.ESCENARIOS for l in Q.IDIOMAS]:
        sel = [f for f in filas if clave == "todos" or f["A0"]["escenario"] == clave.split("/")[0]
               and ("/" not in clave or f["A0"]["idioma"] == clave.split("/")[1])]
        if not sel:
            continue
        g = lambda b, k: sum(bool(f[b][k]) for f in sel)  # noqa: E731
        out[clave] = dict(
            n=len(sel), raiz_recuperada=dict(A0=g("A0", "raiz_recuperada"), A1=g("A1", "raiz_recuperada")),
            oro_en_entrega=dict(A0=g("A0", "puesto_oro"), A1=g("A1", "puesto_oro")),
            verificada=dict(A0=g("A0", "verificada"), A1=g("A1", "verificada")),
            verificadas_ganadas=sum(f["A1"]["verificada"] and not f["A0"]["verificada"] for f in sel),
            verificadas_perdidas=sum(f["A0"]["verificada"] and not f["A1"]["verificada"] for f in sel),
            llamadas=dict(A0=sum(f["A0"]["llamadas"] for f in sel), A1=sum(f["A1"]["llamadas"] for f in sel)))
    return out


async def main_async(conjunto, por_celda, salida, desde_offline=None):
    t0 = perf_counter()
    cs = [c for c in Q.casos(conjunto) if int(c["id"].rsplit(":", 1)[1]) < por_celda]
    filas = []
    with tempfile.TemporaryDirectory(prefix="rl_mcp_tpl_") as tmp:
        tpl = Path(tmp) / "plantilla.db"
        Q.plantilla(tpl).close()
        for i, caso in enumerate(cs):
            fila = {b: await correr_caso(tpl, caso, b) for b in BRAZOS}
            filas.append(fila)
            print(f"[{i + 1}/{len(cs)}] {caso['id']} A0={fila['A0']['puesto_oro']}/{fila['A0']['verificada']} "
                  f"A1={fila['A1']['puesto_oro']}/{fila['A1']['verificada']}", flush=True)
    res = dict(conjunto=conjunto, por_celda=por_celda, protocolo="bc61893", segundos=round(perf_counter() - t0, 1),
               resumen=resumen(filas), casos=filas)
    p6 = all(v["verificadas_perdidas"] <= v["verificadas_ganadas"] for k, v in res["resumen"].items()
             if k in Q.ESCENARIOS) and res["resumen"].get("S3", {}).get("verificadas_perdidas", 0) == 0
    res["criterios"] = {"P6": p6}
    if desde_offline:
        off = {c["id"]: c for c in json.loads(Path(desde_offline).read_text())["casos"]}
        res["coincide_con_offline"] = {b: sum(off[f[b]["id"]][b]["puesto"] == f[b]["puesto_oro"] for f in filas)
                                       for b in BRAZOS}
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "casos"}, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("conjunto", choices=sorted(Q.POR_CELDA))
    ap.add_argument("--por-celda", type=int, default=8)
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--offline", type=Path, help="resultados offline del mismo conjunto, para cruzar puestos")
    a = ap.parse_args()
    asyncio.run(main_async(a.conjunto, a.por_celda, a.salida, a.offline))


if __name__ == "__main__":
    main()
