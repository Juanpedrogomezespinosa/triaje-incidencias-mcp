import json
from pathlib import Path

import pytest

from triaje_mcp.repositorio import Repositorio

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"


@pytest.fixture
def repo(tmp_path) -> Repositorio:
    """Los datos reales (solo lectura) con la salida en un directorio temporal."""
    return Repositorio(datos=DATOS, salida=tmp_path / "salida")


@pytest.fixture
def incidencias() -> list[dict]:
    return json.loads((DATOS / "incidencias.json").read_text(encoding="utf-8"))
