"""Contrato del servidor MCP tal como lo ve el modelo (en memoria, sin red)."""
import asyncio

import pytest

from triaje_mcp import servidor

ESPERADAS = {"listar_incidencias", "leer_incidencia", "buscar_codigo", "leer_fichero", "leer_log_ci",
             "guardar_borrador"}


@pytest.fixture(scope="module")
def herramientas():
    return {t.name: t for t in asyncio.run(servidor.mcp.list_tools())}


def test_expone_exactamente_las_herramientas_previstas(herramientas):
    assert set(herramientas) == ESPERADAS


def test_una_sola_herramienta_de_escritura(herramientas):
    escritura = [n for n, t in herramientas.items() if not t.annotations.read_only_hint]
    assert escritura == ["guardar_borrador"]


def test_todo_esta_descrito_para_el_modelo(herramientas):
    for nombre, t in herramientas.items():
        assert t.description and len(t.description) > 40, nombre
        for param, esquema in t.input_schema.get("properties", {}).items():
            assert esquema.get("description"), f"{nombre}.{param} sin descripción"


def test_el_esquema_del_borrador_restringe_los_valores(herramientas):
    props = herramientas["guardar_borrador"].input_schema["properties"]
    assert props["tipo"]["enum"] == ["bug", "mejora", "duda", "duplicado", "falta_info"]
    assert props["severidad"]["enum"] == ["critica", "alta", "media", "baja"]
    assert set(herramientas["guardar_borrador"].input_schema["required"]) == {
        "id", "tipo", "severidad", "fichero", "duplicado_de", "motivo", "respuesta"}


def test_los_errores_llegan_al_modelo_como_texto_util(monkeypatch, tmp_path):
    from mcp.server.mcpserver.exceptions import ToolError
    monkeypatch.setenv("TRIAJE_SALIDA", str(tmp_path / "salida"))
    with pytest.raises(ToolError, match="Ids válidos"):
        asyncio.run(servidor.mcp.call_tool("leer_incidencia", {"id": "INC-999"}))
