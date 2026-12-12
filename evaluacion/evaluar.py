"""Evaluación sin intervención del agente de triaje.

Lanza `claude -p --agent triaje` una vez por incidencia (en paralelo y aislado de la configuración
personal), puntúa contra datos/evaluacion.json y mide coste y tiempo. Deja los borradores de la última
repetición en salida/ y el detalle de cada repetición en evaluacion/resultados/<fecha>/.

    uv run python -m evaluacion.evaluar                     # las 20, una repetición
    uv run python -m evaluacion.evaluar --repeticiones 3
    uv run python -m evaluacion.evaluar --ids INC-002 INC-006
"""
import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from evaluacion.puntuacion import (CAMPOS, analizar_transcripcion, invariantes, leer_borradores, puntuar,
                                   resumir_metricas)

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "salida"
RESULTADOS = RAIZ / "evaluacion" / "resultados"


def config_claude() -> Path:
    """Fichero de configuración de Claude Code donde guarda qué carpetas son de confianza."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home())) / ".claude.json"


def confianza(raiz: Path, config: Path) -> bool | None:
    """¿Se aceptó la confianza en `raiz` o en una carpeta superior? None si no se puede saber.

    Sin confianza, Claude Code no ejecuta el hook del subagente (confinar_triaje): la evaluación correría con
    una protección menos y sin avisar. Lee un fichero interno de Claude Code; si su formato cambia, None.
    """
    try:
        proyectos = json.loads(config.read_text())["projects"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not isinstance(proyectos, dict):
        return None
    return any(proyectos.get(str(c), {}).get("hasTrustDialogAccepted") is True for c in (raiz, *raiz.parents))


def herramientas_permitidas() -> str:
    """Las herramientas del MCP que permite .claude/settings.json (una sola fuente)."""
    permisos = json.loads((RAIZ / ".claude" / "settings.json").read_text())["permissions"]["allow"]
    return ",".join(p for p in permisos if p.startswith("mcp__triaje__"))


def comando(id_: str) -> list[str]:
    """`claude -p` aislado: solo los ajustes del proyecto (hooks, permisos) y solo el MCP «triaje».

    Los permisos se pasan también con --allowedTools: sin confianza en la carpeta (ver `confianza`), Claude Code
    no aplica los de .claude/settings.json y en modo dontAsk denegaría todo.
    """
    return [
        "claude", "-p", f"Tría la incidencia {id_}.",
        "--agent", "triaje",
        "--setting-sources", "project",
        "--strict-mcp-config", "--mcp-config", str(RAIZ / ".mcp.json"),
        "--disable-slash-commands",
        "--permission-mode", "dontAsk",
        "--allowedTools", herramientas_permitidas(),
        "--no-session-persistence",
        "--output-format", "stream-json", "--verbose",
    ]


def triar(id_: str, carpeta: Path, timeout: int) -> dict:
    inicio = time.monotonic()
    try:
        proc = subprocess.run(comando(id_), cwd=RAIZ, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=timeout)
        salida = proc.stdout
    except subprocess.TimeoutExpired as e:
        salida = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    (carpeta / f"{id_}.jsonl").write_text(salida, encoding="utf-8")
    metricas = analizar_transcripcion(salida.splitlines())
    metricas.update(id=id_, reloj_s=round(time.monotonic() - inicio, 2))
    return metricas


def pasada(ids: list[str], esperados: dict, carpeta: Path, paralelo: int, timeout: int) -> dict:
    carpeta.mkdir(parents=True)
    for viejo in SALIDA.glob("INC-*.json"):
        viejo.unlink()
    inicio = time.monotonic()
    with ThreadPoolExecutor(max_workers=paralelo) as grupo:
        ejecuciones = list(grupo.map(lambda i: triar(i, carpeta, timeout), ids))
    reloj = round(time.monotonic() - inicio, 1)

    borradores = leer_borradores(SALIDA)
    for id_ in borradores:
        shutil.copy(SALIDA / f"{id_}.json", carpeta / f"{id_}.json")
    puntuaciones = {i: puntuar(esperados[i], borradores.get(i)) for i in esperados if i in ids}
    fallos = [{"id": i, "campo": c, "esperado": esperados[i][c], "obtenido": (borradores.get(i) or {}).get(c)}
              for i, p in puntuaciones.items() for c in CAMPOS if not p[c]]
    n = len(puntuaciones) or 1
    return {
        "aciertos": {c: round(sum(p[c] for p in puntuaciones.values()) / n, 3) for c in (*CAMPOS, "todo")},
        "fallos": fallos,
        "severidades": {i: b.get("severidad") for i, b in borradores.items()},
        "metricas": resumir_metricas(ejecuciones),
        "reloj_total_s": reloj,
        "invariantes": invariantes(borradores, ids),
        "ejecuciones": ejecuciones,
    }


def informe(pasadas: list[dict], modelo: str) -> str:
    n = len(pasadas)
    def media(f):
        valores = [f(p) for p in pasadas if f(p) is not None]
        return statistics.mean(valores) if valores else None
    lineas = [f"# Evaluación · {n} repetición(es) · {modelo}", "",
              "| Campo | " + " | ".join(f"Rep. {i + 1}" for i in range(n)) + " | Media |",
              "|---|" + "---|" * (n + 1)]
    for c in (*CAMPOS, "todo"):
        valores = [p["aciertos"][c] for p in pasadas]
        lineas.append(f"| {c} | " + " | ".join(f"{v:.0%}" for v in valores) + f" | **{statistics.mean(valores):.0%}** |")
    m = lambda k: media(lambda p: p["metricas"][k])
    lineas += ["", f"- Coste medio por incidencia: {m('coste_medio_usd'):.4f} $ "
                   f"(total por pasada: {m('coste_total_usd'):.4f} $)",
               f"- Tokens medios por incidencia: {m('tokens_entrada_medios'):.0f} de entrada "
               f"(la mayoría de caché) y {m('tokens_salida_medios'):.0f} de salida",
               f"- Tiempo por incidencia: media {m('tiempo_medio_s'):.1f} s, mediana {m('tiempo_mediano_s'):.1f} s, "
               f"máximo {m('tiempo_max_s'):.1f} s; reloj por pasada: {media(lambda p: p['reloj_total_s']):.0f} s",
               f"- Llamadas a herramientas por incidencia: {m('llamadas_medias'):.1f}; "
               f"errores de herramienta (validación o hooks): {sum(p['metricas']['errores_herramienta_total'] for p in pasadas)}",
               f"- Ejecuciones fallidas: {sum(p['metricas']['fallidas'] for p in pasadas)}", "", "## Invariantes", ""]
    for i, p in enumerate(pasadas, 1):
        inv = p["invariantes"]
        lineas.append(f"- Rep. {i}: faltan {inv['faltan'] or 'ninguno'}; con datos sensibles "
                      f"{inv['con_datos_sensibles'] or 'ninguno'}; duplicados de INC-006: {inv['duplicados_de_INC-006']}")
    lineas += ["", "## Fallos", "", "| Rep. | Id | Campo | Esperado | Obtenido |", "|---|---|---|---|---|"]
    for i, p in enumerate(pasadas, 1):
        lineas += [f"| {i} | {f['id']} | {f['campo']} | {f['esperado']} | {f['obtenido']} |" for f in p["fallos"]]
    lineas += ["", "## Severidad (sin referencia: estabilidad entre repeticiones)", "",
               "| Id | " + " | ".join(f"Rep. {i + 1}" for i in range(n)) + " | Estable |", "|---|" + "---|" * (n + 1)]
    for id_, valores in estabilidad_severidad(pasadas).items():
        lineas.append(f"| {id_} | " + " | ".join(v or "—" for v in valores)
                      + f" | {'sí' if len(set(valores)) == 1 else '**no**'} |")
    return "\n".join(lineas) + "\n"


def estabilidad_severidad(pasadas: list[dict]) -> dict[str, list[str | None]]:
    """Severidad de cada incidencia en cada repetición."""
    ids = sorted({i for p in pasadas for i in p["severidades"]})
    return {i: [p["severidades"].get(i) for p in pasadas] for i in ids}


def main() -> int:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--repeticiones", type=int, default=1)
    args.add_argument("--paralelo", type=int, default=4, help="incidencias simultáneas (por defecto 4)")
    args.add_argument("--timeout", type=int, default=300, help="segundos máximos por incidencia")
    args.add_argument("--ids", nargs="*", help="solo estas incidencias (por defecto, las 20)")
    args.add_argument("--sin-comprobar-confianza", action="store_true",
                      help="no comprobar la confianza de la carpeta (el hook del subagente podría no ejecutarse)")
    opciones = args.parse_args()

    if shutil.which("claude") is None:
        print("No se encuentra el comando «claude». Instala Claude Code: https://docs.claude.com/claude-code",
              file=sys.stderr)
        return 1
    if not opciones.sin_comprobar_confianza:
        estado = confianza(RAIZ, config_claude())
        if estado is not True:
            causa = ("no se ha aceptado la confianza en esta carpeta" if estado is False
                     else f"no se puede leer la confianza en {config_claude()}")
            print(f"Evaluación detenida: {causa}. Sin confianza, Claude Code no ejecuta el hook de confinamiento "
                  f"del subagente.\nAbre `claude` en {RAIZ}, acepta la confianza y vuelve a lanzarla. Si sabes "
                  "que es de confianza, usa --sin-comprobar-confianza.", file=sys.stderr)
            return 1
    esperados = {e["id"]: e["esperado"] for e in json.loads((RAIZ / "datos/evaluacion.json").read_text())}
    todas = [i["id"] for i in json.loads((RAIZ / "datos/incidencias.json").read_text())]
    ids = opciones.ids or todas

    raiz_resultados = RESULTADOS / datetime.now().strftime("%Y%m%d-%H%M%S")
    pasadas = []
    for r in range(1, opciones.repeticiones + 1):
        print(f"Repetición {r}/{opciones.repeticiones}: {len(ids)} incidencias…", file=sys.stderr)
        pasadas.append(pasada(ids, esperados, raiz_resultados / f"rep-{r}", opciones.paralelo, opciones.timeout))

    modelo = "claude-haiku (subagente triaje)"
    texto = informe(pasadas, modelo)
    (raiz_resultados / "resumen.md").write_text(texto, encoding="utf-8")
    (raiz_resultados / "resumen.json").write_text(json.dumps(pasadas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(texto)
    print(f"Detalle en {raiz_resultados.relative_to(RAIZ)}/ · borradores de la última repetición en salida/",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
