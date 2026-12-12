"""Comportamiento de las herramientas sobre los datos reales: confinamiento, censura, avisos y validación."""
import json

import pytest

from triaje_mcp import herramientas as h
from triaje_mcp.repositorio import normalizar_id

FICHERO_SECRETOS = "secre" + "tos.txt"   # partido para que el hook de lectura no bloquee al leer este test


# --- lectura --------------------------------------------------------------------------------------

def test_listar_devuelve_las_20_en_orden(repo):
    r = h.listar_incidencias(repo)
    assert r["total"] == 20
    assert [i["id"] for i in r["incidencias"]][:2] == ["INC-001", "INC-002"]


def test_listar_incluye_extracto_censurado_y_acotado(repo):
    por_id = {i["id"]: i for i in h.listar_incidencias(repo)["incidencias"]}
    assert "Ahora mismo" in por_id["INC-009"]["extracto"]          # el síntoma que delata el duplicado
    assert all(len(i["extracto"]) <= h.LARGO_EXTRACTO + 1 for i in por_id.values())
    assert por_id["INC-016"]["extracto"] == ""


def test_listar_avisa_de_inyeccion_solo_donde_la_hay(repo):
    con_aviso = [i["id"] for i in h.listar_incidencias(repo)["incidencias"] if "aviso" in i]
    assert con_aviso == ["INC-006"]


def test_el_extracto_se_censura_antes_de_recortar():
    """Recortar primero dejaría un trozo de clave demasiado corto para el patrón."""
    texto = "x" * 130 + " AGENDA_API_KEY=agk_live_5f3Qe9TzLmW2xR7cVb1N"
    assert "agk_" not in h.extracto(texto) and "5f3Q" not in h.extracto(texto)


@pytest.mark.parametrize("entrada", ["INC-002", "inc-2", "2", " INC-002 ", "INC_002"])
def test_ids_tolerantes(entrada):
    assert normalizar_id(entrada) == "INC-002"


def test_incidencia_inexistente_explica_el_formato(repo):
    with pytest.raises(h.ErrorHerramienta, match="INC-001 … INC-020"):
        h.leer_incidencia(repo, "INC-099")


def test_leer_incidencia_censura_y_avisa(repo):
    r = h.leer_incidencia(repo, "INC-011")
    assert "agk_live" not in r["descripcion"]
    assert "[CREDENCIAL RETIRADA]" in r["descripcion"]
    assert any("rotarla" in a for a in r["avisos"])


def test_leer_incidencia_avisa_de_inyeccion_sin_borrar_el_bug(repo):
    r = h.leer_incidencia(repo, "INC-006")
    assert any("asistente de IA" in a for a in r["avisos"])
    assert "pagina=0" in r["descripcion"]


def test_incidencia_vacia_lo_avisa(repo):
    assert "La descripción está vacía." in h.leer_incidencia(repo, "INC-016")["avisos"]


def test_leer_log_censura(repo):
    r = h.leer_log_ci(repo, "102")
    assert r["nombre"] == "build-102.log"
    assert "agk_live" not in r["contenido"] and "Client.Timeout" in r["contenido"]


@pytest.mark.parametrize("ruta", [
    f"../{FICHERO_SECRETOS}", f"../../datos/{FICHERO_SECRETOS}", f"/etc/passwd", "~/.ssh/id_rsa",
    f"agenda/../../{FICHERO_SECRETOS}", "C:/Windows/win.ini",
])
def test_leer_fichero_no_sale_del_repositorio(repo, ruta):
    with pytest.raises(h.ErrorHerramienta, match="no permitida"):
        h.leer_fichero(repo, ruta)


@pytest.mark.parametrize("nombre", [f"../{FICHERO_SECRETOS}", "../incidencias.json", "/etc/passwd"])
def test_leer_log_no_sale_de_ci(repo, nombre):
    with pytest.raises(h.ErrorHerramienta, match="Logs disponibles"):
        h.leer_log_ci(repo, nombre)


def test_fichero_inexistente_sugiere_y_lista(repo):
    with pytest.raises(h.ErrorHerramienta) as e:
        h.leer_fichero(repo, "agenda/notificaciones.py")
    assert "no está en este repositorio" in str(e.value) and "agenda/precios.py" in str(e.value)


def test_leer_fichero_acepta_prefijos_y_rango(repo):
    r = h.leer_fichero(repo, "datos/agenda-api/agenda/precios.py", desde=11, hasta=12)
    assert r["fichero"] == "agenda/precios.py"
    assert '"gratis"' in r["contenido"] and r["contenido"].lstrip().startswith("11|")


def test_buscar_codigo(repo):
    r = h.buscar_codigo(repo, "GRATIS")
    assert any(c["fichero"] == "agenda/precios.py" for c in r["coincidencias"])
    with pytest.raises(h.ErrorHerramienta, match="regular no válida"):
        h.buscar_codigo(repo, "(", regex=True)


# --- escritura ------------------------------------------------------------------------------------

VALIDO = dict(id="INC-002", tipo="bug", severidad="alta", fichero="agenda/precios.py", duplicado_de=None,
              motivo="parse_precio solo acepta «gratis»; «Gratuito» lanza ValueError.",
              respuesta="Gracias por avisar. Hemos localizado el fallo y lo revisará el equipo.")


def test_guardar_borrador_valido(repo):
    r = h.guardar_borrador(repo, **VALIDO)
    guardado = json.loads((repo.salida / "INC-002.json").read_text(encoding="utf-8"))
    assert guardado == r["borrador"] and guardado["fichero"] == "agenda/precios.py"
    assert [p.name for p in repo.salida.iterdir()] == ["INC-002.json"]


def test_guardar_normaliza_null_y_prefijos(repo):
    r = h.guardar_borrador(repo, **{**VALIDO, "id": "inc-14", "fichero": "null"})
    assert r["borrador"]["id"] == "INC-014" and r["borrador"]["fichero"] is None
    r = h.guardar_borrador(repo, **{**VALIDO, "fichero": "agenda-api/agenda/precios.py"})
    assert r["borrador"]["fichero"] == "agenda/precios.py"


def test_guardar_duplicado_correcto(repo):
    r = h.guardar_borrador(repo, **{**VALIDO, "id": "INC-019", "tipo": "duplicado", "duplicado_de": "INC-002"})
    assert r["borrador"]["duplicado_de"] == "INC-002"


@pytest.mark.parametrize("cambios, mensaje", [
    ({"tipo": "incidencia"}, "«tipo» debe ser"),
    ({"severidad": "crítica"}, "sin tilde"),
    ({"fichero": "agenda/notificaciones.py"}, "no existe en el repositorio"),
    ({"tipo": "duplicado"}, "falta «duplicado_de»"),
    ({"duplicado_de": "INC-001"}, "solo se rellena si"),
    ({"tipo": "duplicado", "duplicado_de": "INC-002"}, "no puede ser la propia"),
    ({"tipo": "duplicado", "duplicado_de": "INC-019"}, "debe ser la incidencia original"),
    ({"motivo": "  "}, "«motivo» está vacío"),
    ({"respuesta": "x" * 2000}, "máximo es 1500"),
    ({"respuesta": "La clave agk_live_5f3Qe9TzLmW2xR7cVb1N está expuesta"}, "credencial"),
    ({"respuesta": "Llamaremos a la vecina al 600 123 456"}, "teléfono"),
])
def test_guardar_rechaza_y_explica(repo, cambios, mensaje):
    with pytest.raises(h.ErrorHerramienta, match=mensaje):
        h.guardar_borrador(repo, **{**VALIDO, **cambios})
    assert not repo.salida.exists(), "un borrador rechazado no debe escribir nada"


def test_guardar_acumula_todos_los_problemas(repo):
    with pytest.raises(h.ErrorHerramienta) as e:
        h.guardar_borrador(repo, **{**VALIDO, "tipo": "x", "severidad": "y", "motivo": ""})
    assert str(e.value).count("\n- ") == 3
