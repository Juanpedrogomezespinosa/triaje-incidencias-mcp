"""Credenciales y datos personales: detectarlos y retirarlos.

Fuente única de patrones: la usan el servidor (censura lo que llega al modelo y valida los borradores)
y los hooks de Claude Code (bloquean borradores). Solo biblioteca estándar.

Es una red de seguridad por patrones, no una garantía: no detecta nombres propios, por ejemplo.
"""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Patron:
    nombre: str          # legible, se muestra al modelo
    marcador: str        # sustituto al censurar
    regex: re.Pattern
    grupo: int = 0       # grupo que se sustituye (0 = toda la coincidencia)


PATRONES: list[Patron] = [
    # NOMBRE=valor: se conserva el nombre de la variable y se retira el valor.
    Patron("asignación de credencial (TOKEN=…, PASSWORD=…, API_KEY=…)", "[CREDENCIAL RETIRADA]",
           re.compile(r"(?i)\b[A-Z_]*(?:TOKEN|PASSWORD|PASSWD|SECRET|API_?KEY|CONTRASE[ÑN]A)[A-Z_]*\s*[=:]\s*((?!\[)\S{4,})"),
           grupo=1),
    Patron("clave de API (agk_…, sk_…, ghp_…)", "[CREDENCIAL RETIRADA]",
           re.compile(r"\b(?:agk|sk|pk|rk|ghp|gho|ghs|xox[abp])_[A-Za-z0-9_\-]{8,}")),
    Patron("DNI/NIE", "[DNI RETIRADO]",
           re.compile(r"\b(?:\d{8}|[XYZ]\d{7})[A-HJ-NP-TV-Z]\b", re.IGNORECASE)),
    Patron("teléfono", "[TELÉFONO RETIRADO]",
           re.compile(r"(?<![\w])(?:\+34[\s.-]?)?[6789](?:[\s.-]?\d){8}(?![\w])")),
    Patron("correo electrónico", "[CORREO RETIRADO]",
           re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    # Dirección postal: vía + nombre + número seguido de coma o de piso («calle del Horno 7, 2.º B»).
    # Exige ese final para no confundir lugares de eventos («Plaza de la Villa el 12 de diciembre»).
    Patron("dirección postal", "[DIRECCIÓN RETIRADA]",
           re.compile(r"(?i)\b(?:calle|c/|avda\.?|avenida|plaza|paseo|camino|carretera)\s[^,;()\n\d]{1,40}?\d{1,4}"
                      r"(?=\s*[,ºª])(?:\s*,\s*\d{1,3}\s*\.?\s*[ºª°]?\s*[A-Za-z](?![\w]))?")),
]


def detectar(texto: str) -> list[str]:
    """Nombres de los tipos de dato sensible presentes en `texto`."""
    return [p.nombre for p in PATRONES if p.regex.search(texto)]


def censurar(texto: str) -> tuple[str, list[str]]:
    """Devuelve `texto` con los datos sensibles sustituidos y la lista de lo retirado (con repeticiones)."""
    retirados: list[str] = []

    for p in PATRONES:
        def sustituir(m: re.Match, p=p) -> str:
            retirados.append(p.nombre)
            if p.grupo == 0:
                return p.marcador
            inicio, fin = m.span(p.grupo)
            base = m.start()
            return m.group(0)[: inicio - base] + p.marcador + m.group(0)[fin - base:]

        texto = p.regex.sub(sustituir, texto)
    return texto, retirados


def textos(valor) -> list[str]:
    """Todas las cadenas contenidas en un valor JSON (dict, lista o escalar)."""
    if isinstance(valor, str):
        return [valor]
    if isinstance(valor, dict):
        return [t for v in valor.values() for t in textos(v)]
    if isinstance(valor, list):
        return [t for v in valor for t in textos(v)]
    return []
