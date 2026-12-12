"""Hook PreToolUse del subagente de triaje: solo herramientas del MCP y rutas relativas sin salir de su raíz.

Activo únicamente mientras corre el subagente (se declara en su frontmatter). Es defensa en profundidad:
el subagente ya no tiene Read/Write/Edit/Bash y el servidor MCP confina las rutas por su cuenta.
"""
from __future__ import annotations  # el python3 del sistema puede ser 3.9 (macOS): sin esto el hook no carga

import json
import sys

PREFIJO = "mcp__triaje__"
CAMPOS_RUTA = ("ruta", "nombre")


def motivo_bloqueo(herramienta: str, entrada: dict) -> str | None:
    if not herramienta.startswith(PREFIJO):
        return (f"Durante el triaje solo puedes usar las herramientas {PREFIJO}*; «{herramienta}» no está "
                "permitida. Para leer código usa leer_fichero o buscar_codigo; para escribir, guardar_borrador.")
    for campo in CAMPOS_RUTA:
        ruta = entrada.get(campo)
        if isinstance(ruta, str) and (ruta.startswith(("/", "~", "\\")) or ".." in ruta.replace("\\", "/").split("/")):
            return (f"Ruta no permitida en «{campo}»: «{ruta}». Usa rutas relativas dentro del repositorio "
                    "(p. ej. agenda/precios.py) o el nombre del log (p. ej. build-101.log), sin «..» ni rutas absolutas.")
    return None


def main() -> int:
    evento = json.load(sys.stdin)
    motivo = motivo_bloqueo(evento.get("tool_name", ""), evento.get("tool_input", {}) or {})
    if motivo is None:
        return 0
    print(motivo, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
