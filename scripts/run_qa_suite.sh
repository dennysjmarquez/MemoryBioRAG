#!/bin/bash
set -e

# Directorio raíz del proyecto
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
PARENT_DIR="$(dirname "$DIR")"

# 1. Cargar .env.local si existe (para variables y overrides locales)
if [ -f "$PARENT_DIR/.env.local" ]; then
    echo "Cargando variables desde .env.local..."
    set -a
    # shellcheck disable=SC1091
    source "$PARENT_DIR/.env.local"
    set +a
fi

# QA exploratoria de canal 2: usa una fixture sintética temporal, no el snapshot
# canónico ni BIORAG_PATH. No altera los criterios de la suite de 921 casos.
if [ "${1:-}" = "--canal2" ]; then
    shift
    if [ "$#" -ne 0 ]; then
        echo "Uso: ./scripts/run_qa_suite.sh --canal2" >&2
        exit 2
    fi
    exec python3 "$PARENT_DIR/scripts/qa_transferencia_pistas_c2.py"
fi

if [ "${1:-}" = "--fuerza-vinculo" ]; then
    shift
    if [ "$#" -ne 0 ]; then
        echo "Uso: ./scripts/run_qa_suite.sh --fuerza-vinculo" >&2
        exit 2
    fi
    exec python3 "$PARENT_DIR/scripts/qa_fuerza_vinculo.py"
fi

# 2. Resolver DB origen: BIORAG_PATH explícito > Snapshot oficial > DB viva del repo
DEFAULT_SNAPSHOT="$PARENT_DIR/snapshots/qa_escape_qcr_20260811.db"
if [ -n "$BIORAG_PATH" ]; then
    SRC_DB="$BIORAG_PATH"
    echo "Usando BIORAG_PATH explícito como origen: $SRC_DB"
elif [ -f "$DEFAULT_SNAPSHOT" ]; then
    SRC_DB="$DEFAULT_SNAPSHOT"
    echo "BIORAG_PATH no definido -> Usando snapshot oficial: $SRC_DB"
else
    SRC_DB="${HOME}/.biorag/memory_biorag.db"
    echo "BIORAG_PATH no definido ni snapshot encontrado -> Usando DB canónica del usuario: $SRC_DB"
fi

if [ ! -f "$SRC_DB" ]; then
    echo "ERROR: No existe la base de datos origen: $SRC_DB" >&2
    exit 1
fi
# evaluar_qa.py solo ve la copia (BIORAG_PATH se reescribe abajo): así sabe cuál es la
# base original, para decir si es el snapshot oficial y qué neurona tiene (qa_neurona.py).
export BIORAG_QA_ORIGEN="$SRC_DB"

# 3. Copia aislada FRESCA por fase (R3: DB fresca por configuración — ninguna fase
# ve escrituras de otra (medido: el eval hub auto-crea sinapsis). El original nunca se toca.
QA_DB="$PARENT_DIR/MemoryBioRAG_Data/memory_biorag_qa_run.db"
copia_fresca() {
    echo "Creando copia aislada fresca desde: $SRC_DB"
    rm -f "$QA_DB" "$QA_DB-wal" "$QA_DB-shm"
    python3 -c "
import sqlite3
src = sqlite3.connect('$SRC_DB')
dst = sqlite3.connect('$QA_DB')
# usar checkpoint en modo solo-lectura (no reescribe el archivo principal):
src.execute('PRAGMA wal_checkpoint(PASSIVE);')
src.backup(dst)
src.close()
dst.close()
"
    export BIORAG_PATH="$QA_DB"
}
copia_fresca

# 4. Exportar BIORAG_PATH a la copia para TODOS los hijos
echo "BIORAG_PATH exportado a copia aislada: $BIORAG_PATH"

# 5. Función de limpieza
cleanup() {
    echo "Limpiando copia temporal..."
    rm -f "$QA_DB" "$QA_DB-wal" "$QA_DB-shm"
}
trap cleanup EXIT

# 5b. Mensaje explícito si algún paso falla (v30.1).
# Con `set -e` un fallo terminaba con el error crudo de bash ("exit status 1") y la
# limpieza del trap, sin explicar nada. Desde v30.1 evaluar_qa.py sale con código 1
# cuando el gate de regresión no se cumple, así que este aviso es lo primero que hay
# que ver al fallar la suite.
on_error() {
    codigo=$?
    echo "" >&2
    echo "================================================================================" >&2
    echo "          LA SUITE TERMINÓ EN ROJO (código $codigo)" >&2
    echo "================================================================================" >&2
    echo "Causa más probable: el GATE DE REGRESIÓN de evaluar_qa.py detectó métricas por" >&2
    echo "debajo de la baseline oficial (Recall@5 >= 97.0%, <= 24 fallos, <= 15% FP)." >&2
    echo "" >&2
    echo "El detalle está arriba en el informe y en:" >&2
    echo "  scripts/qa_metrics.json     métricas de esta corrida (machine-readable)" >&2
    echo "  scripts/casos_fallidos.jsonl  caso por caso" >&2
    echo "" >&2
    echo "Si es una corrida exploratoria (ablación, experimento) y esperabas este resultado:" >&2
    echo "  BIORAG_QA_GATE=0 ./scripts/run_qa_suite.sh" >&2
    echo "" >&2
    echo "Otras causas posibles: un test de pytest fallido o un error en los pasos [2/5]," >&2
    echo "[3/5] o [4/5]. Revisa la salida anterior a este mensaje." >&2
    echo "================================================================================" >&2
}
trap on_error ERR

echo "================================================================================"
echo "          INICIANDO SUITE INTEGRAL DE CALIDAD Y REGRESIÓN BIORAG"
echo "================================================================================"

# Opción para regenerar la baseline si se solicita
if [ "$1" == "--generate-baseline" ] || [ "$1" == "generate" ]; then
    echo "Regenerando QA baseline..."
    python3 "$PARENT_DIR/scripts/generar_casos_qa.py"
    cp "$PARENT_DIR/scripts/casos_qa.jsonl" "$PARENT_DIR/scripts/casos_qa_baseline_v1.jsonl"
    echo "Baseline regenerada y almacenada en casos_qa_baseline_v1.jsonl."
    shift
fi

# Flag para correr solo pruebas rápidas/unitarias
if [ "$1" == "--unit" ] || [ "$1" == "-u" ] || [ "$1" == "--quick" ]; then
    RUN_QA_921=false
    shift
else
    RUN_QA_921=true
fi

# Flag para correr solo evaluación QA 921
if [ "$1" == "--qa-only" ]; then
    RUN_UNIT=false
    shift
else
    RUN_UNIT=true
fi

if [ "$RUN_UNIT" = true ]; then
    echo ""
    echo "─── [1/5] TESTS UNITARIOS (Pytest) ─────────────────────────────────────────────"
    python3 -m pytest "$PARENT_DIR/tests/" -v

    echo ""
    echo "─── [2/5] INVARIANTES DE SCORING HÍBRIDO (Monotonía y Preservación) ────────────"
    python3 "$PARENT_DIR/scripts/test_regresion_scoring.py"

    echo ""
    copia_fresca  # R3: clon nuevo para esta fase
    echo "─── [3/5] SUITE CONCEPT HUB (Búsqueda Semántica Pura sin Overlap Léxico) ───────"
    python3 "$PARENT_DIR/scripts/test_concept_hub.py"

    echo ""
    copia_fresca  # R3: clon nuevo para esta fase
    echo "─── [4/5] SUITE ABISMO LÉXICO (EXP-Q Rescate por Grafo Sináptico) ──────────────"
    python3 "$PARENT_DIR/scripts/test_abismo_lexico.py"
fi

if [ "$RUN_UNIT" = true ]; then
    echo ""
    echo "─── 🧠 ESTRELLA C3 — NEURONA DE ORDENAMIENTO DE ASOCIACIONES ──────────────────────────────────"
    echo "Ejecutando búsquedas de prueba por MCP; el resumen aparece al terminar."
    # El resumen no necesita trazas rutinarias de las bases temporales.
    # Capturar ambos flujos y mostrar todo si falla el piloto.
    if piloto_log=$(mktemp); then
        if python3 "$PARENT_DIR/scripts/qa_transferencia_pistas_c2.py" --resumen >"$piloto_log" 2>&1; then
            awk '!/^\[PMI\] Corpus recalculado: 0 nodos, 0 pares, 0\.0ms$/ && !/^\[TRACE\] 1\.8 Snap: /' "$piloto_log"
        else
            cat "$piloto_log" >&2
            echo "Piloto C3 sin resultado; el gate canónico se ejecutará por separado." >&2
        fi
        rm -f "$piloto_log"
    else
        echo "Piloto C3 sin resultado: no se pudo crear el log temporal." >&2
    fi
    echo ""
    echo "─── PRUEBA EXTRA: ¿DAR MÁS PESO A UN ENLACE AYUDA A MOSTRARLO? ──────────────────────"
    if ! python3 "$PARENT_DIR/scripts/qa_fuerza_vinculo.py"; then
        echo "Sonda Fuerza sin resultado; el gate canónico se ejecutará por separado." >&2
    fi
fi

if [ "$RUN_QA_921" = true ]; then
    echo ""
        copia_fresca  # R3: clon nuevo para esta fase
    echo "─── [5/5] EVALUACIÓN GLOBAL QA (921 Casos de Regresión Canónica) ───────────────"
    python3 "$PARENT_DIR/scripts/evaluar_qa.py" "$@"
fi

echo ""
echo "================================================================================"
echo "          SUITE DE EVALUACIÓN BIORAG FINALIZADA CON ÉXITO"
echo "================================================================================"