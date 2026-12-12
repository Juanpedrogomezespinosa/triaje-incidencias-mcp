"""Los hooks se ejecutan como los ejecuta Claude Code: `python3 lanzar.py <hook>`, con el evento JSON por stdin.

Código de salida 2 = bloqueado (el texto de stderr llega al modelo); 0 = permitido. El lanzador hace que
fallen cerrado: cualquier error del hook bloquea.
Los hooks no dependen del venv: .claude/settings.json los lanza con el python3 que haya en el PATH. Con
`uv run pytest` ese es el del venv, así que test_hooks_con_python_del_sistema los repite con /usr/bin/python3,
que en macOS es 3.9: un hook que no carga sale con código 1 y Claude Code lo trata como «permitido».
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from .conftest import RAIZ

HOOKS = RAIZ / ".claude" / "hooks"
PYTHON = shutil.which("python3")
S = "secre" + "tos.txt"   # partido para que el hook de lectura no bloquee al leer este test


def ejecutar(hook: str, evento: dict | str, python: str = PYTHON) -> subprocess.CompletedProcess:
    entrada = evento if isinstance(evento, str) else json.dumps(evento)
    return subprocess.run([python, str(HOOKS / "lanzar.py"), hook], input=entrada,
                          capture_output=True, text=True, timeout=10)


@pytest.mark.parametrize("respuesta, bloquea", [
    ("Gracias, lo revisamos.", False),
    ("El 2026-12-13 de 23:00 a 02:00, ev-103, INC-019, por_pagina=20", False),
    ("Thanks! The English title of the castle tour is missing.", False),
    ("Recomendamos rotar la AGENDA_API_KEY=[CREDENCIAL RETIRADA] cuanto antes.", False),
    ("la clave es agk_live_5f3Qe9TzLmW2xR7cVb1N", True),
    ("Remedios (DNI 12345678Z)", True),
    ("llamar al 600 123 456", True),
    ("DEPLOY_TOKEN=abcd1234xyz", True),
    ("vive en calle del Horno 7, 2.º B", True),
])
def test_proteger_borrador(respuesta, bloquea):
    r = ejecutar("proteger_borrador.py", {"tool_name": "mcp__triaje__guardar_borrador",
                                          "tool_input": {"id": "INC-012", "motivo": "x", "respuesta": respuesta}})
    assert r.returncode == (2 if bloquea else 0), r.stderr
    if bloquea:
        assert "guardar_borrador" in r.stderr   # le dice al modelo cómo seguir


@pytest.mark.parametrize("entrada, bloquea", [
    ({"file_path": f"/x/datos/{S}"}, True),
    ({"command": f"cat ../{S}"}, True),
    ({"command": "cat .env"}, True),
    ({"file_path": "/x/.env.local"}, True),
    ({"pattern": "TOKEN", "path": f"datos/{S}"}, True),
    ({"file_path": "/x/.venv/lib/x.py"}, False),
    ({"file_path": "/x/.envrc"}, False),
    ({"file_path": "/x/datos/agenda-api/agenda/precios.py"}, False),
    ({"command": "uv run pytest"}, False),
])
def test_proteger_lectura(entrada, bloquea):
    assert ejecutar("proteger_lectura.py", {"tool_name": "Read", "tool_input": entrada}).returncode == (
        2 if bloquea else 0)


@pytest.mark.parametrize("herramienta, entrada, bloquea", [
    ("Read", {"file_path": "x"}, True),
    ("Bash", {"command": "ls"}, True),
    ("Write", {"file_path": "salida/x.json"}, True),
    ("mcp__triaje__leer_fichero", {"ruta": "agenda/precios.py"}, False),
    ("mcp__triaje__leer_fichero", {"ruta": f"../{S}"}, True),
    ("mcp__triaje__leer_log_ci", {"nombre": "/etc/passwd"}, True),
    ("mcp__triaje__guardar_borrador", {"id": "INC-002"}, False),
])
def test_confinar_triaje(herramienta, entrada, bloquea):
    r = ejecutar("confinar_triaje.py", {"tool_name": herramienta, "tool_input": entrada})
    assert r.returncode == (2 if bloquea else 0), r.stderr


PYTHON_SISTEMA = "/usr/bin/python3"


@pytest.mark.skipif(not Path(PYTHON_SISTEMA).exists(), reason="no hay /usr/bin/python3")
@pytest.mark.parametrize("hook, evento", [
    ("proteger_borrador.py", {"tool_name": "mcp__triaje__guardar_borrador",
                              "tool_input": {"respuesta": "llamar al 600 123 456"}}),
    ("proteger_lectura.py", {"tool_name": "Read", "tool_input": {"file_path": f"datos/{S}"}}),
    ("confinar_triaje.py", {"tool_name": "Read", "tool_input": {"file_path": "x"}}),
])
def test_hooks_con_python_del_sistema(hook, evento):
    """Bloquean también con el python3 del sistema (3.9 en macOS), no solo con el del venv."""
    r = ejecutar(hook, evento, PYTHON_SISTEMA)
    assert r.returncode == 2, r.stderr


@pytest.mark.parametrize("codigo", [
    "def f(:\n",                                      # no compila
    "import modulo_que_no_existe\n",                  # import roto
    "raise TypeError('sintaxis de otra versión')\n",  # falla al cargar, como el de Python 3.9
    "import sys\nsys.exit(1)\n",                     # sale con un código que Claude Code toma por «permitido»
])
def test_hook_roto_bloquea(tmp_path, codigo):
    """Un hook que falla no deja pasar la acción: bloquea y lo dice."""
    roto = tmp_path / "roto.py"
    roto.write_text(codigo)
    r = ejecutar(str(roto), {"tool_name": "Read", "tool_input": {}})
    assert r.returncode == 2


@pytest.mark.parametrize("hook", ["proteger_borrador.py", "proteger_lectura.py", "confinar_triaje.py"])
def test_entrada_invalida_bloquea(hook):
    r = ejecutar(hook, "esto no es JSON")
    assert r.returncode == 2
    assert "Avisa a la persona" in r.stderr


def test_hook_inexistente_bloquea():
    assert ejecutar("no_existe.py", {"tool_name": "Read", "tool_input": {}}).returncode == 2
