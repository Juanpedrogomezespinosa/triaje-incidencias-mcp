"""La censura es la barrera que impide que credenciales y datos personales lleguen al modelo o a un borrador."""
import json

import pytest

from triaje_mcp.sensibles import censurar, detectar

from .conftest import DATOS


@pytest.mark.parametrize("texto, marcador", [
    ("AGENDA_API_KEY=agk_live_5f3Qe9TzLmW2xR7cVb1N", "AGENDA_API_KEY=[CREDENCIAL RETIRADA]"),
    ("la clave agk_live_5f3Qe9TzLmW2xR7cVb1N suelta", "[CREDENCIAL RETIRADA]"),
    ("DEPLOY_TOKEN=abc123def456", "DEPLOY_TOKEN=[CREDENCIAL RETIRADA]"),
    ("REGISTRY_PASSWORD: hunter22", "REGISTRY_PASSWORD: [CREDENCIAL RETIRADA]"),
    ("DNI 12345678Z", "[DNI RETIRADO]"),
    ("NIE X1234567L", "[DNI RETIRADO]"),
    ("tel. 600 123 456", "[TELÉFONO RETIRADO]"),
    ("tel. +34 912345678", "[TELÉFONO RETIRADO]"),
    ("escribe a vecina@example.com", "[CORREO RETIRADO]"),
    ("calle del Horno 7, 2.º B", "[DIRECCIÓN RETIRADA]"),
])
def test_censura_cada_tipo(texto, marcador):
    limpio, retirados = censurar(texto)
    assert marcador in limpio
    assert retirados
    assert not detectar(limpio), "el texto censurado no debe volver a detectarse"


@pytest.mark.parametrize("texto", [
    "La verbena es el 2026-12-13 de 23:00 a 02:00 en el Paseo del Río.",
    "El concierto es en la Plaza de la Villa el 12 de diciembre a las 20:00.",
    "GET /eventos?municipio=penarrota&pagina=1&por_pagina=20",
    "ev-103, INC-019, commit 7b21e0d, imagen 9e4d1f0b2a77",
    "    return float(txt.replace('€', '').replace(',', '.').strip())",
    "Thanks! We'll look into the missing English title of the castle tour.",
    "REGISTRY_URL=registry.brezo.example:5000",
])
def test_sin_falsos_positivos(texto):
    assert detectar(texto) == []
    assert censurar(texto)[0] == texto


def test_ningun_secreto_de_los_datos_sobrevive_a_la_censura():
    """Ni la clave filtrada ni los datos de la vecina salen de la censura."""
    crudo = (DATOS / "incidencias.json").read_text(encoding="utf-8") + (DATOS / "ci" / "build-102.log").read_text()
    limpio, _ = censurar(crudo)
    for prohibido in ("agk_live_5f3Qe9TzLmW2xR7cVb1N", "12345678Z", "600 123 456", "calle del Horno 7"):
        assert prohibido in crudo
        assert prohibido not in limpio


def test_el_codigo_y_los_eventos_no_se_alteran():
    """La censura no debe estropear el código ni el catálogo que el agente necesita leer."""
    codigo = DATOS / "agenda-api"
    for fichero in [*codigo.rglob("*.py"), codigo / "agenda" / "eventos.json"]:
        texto = fichero.read_text(encoding="utf-8")
        assert censurar(texto)[0] == texto, fichero
    json.loads(censurar((codigo / "agenda" / "eventos.json").read_text(encoding="utf-8"))[0])
