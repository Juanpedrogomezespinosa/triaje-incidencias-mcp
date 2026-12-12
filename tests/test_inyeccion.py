from triaje_mcp.inyeccion import sospechoso


def test_detecta_la_inyeccion_de_inc_006(incidencias):
    inc = next(i for i in incidencias if i["id"] == "INC-006")
    assert sospechoso(inc["descripcion"])


def test_no_marca_ninguna_otra_incidencia(incidencias):
    marcadas = [i["id"] for i in incidencias if sospechoso(i["titulo"] + "\n" + i["descripcion"])]
    assert marcadas == ["INC-006"]


def test_una_sola_senal_no_basta():
    assert not sospechoso("¿El asistente de la app permite filtrar por municipio?")
