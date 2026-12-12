"""Detección de credenciales y datos personales. Solo biblioteca estándar: lo usan los hooks."""
import re

# (nombre legible, patrón). El nombre se muestra al modelo para que sepa qué quitar.
PATRONES: list[tuple[str, re.Pattern]] = [
    ("clave de API (agk_…, sk_…, ghp_…)",
     re.compile(r"\b(?:agk|sk|pk|rk|ghp|gho|ghs|xox[abp])_[A-Za-z0-9_\-]{8,}")),
    ("asignación de credencial (TOKEN=…, PASSWORD=…, API_KEY=…)",
     re.compile(r"(?i)\b[A-Z_]*(?:TOKEN|PASSWORD|PASSWD|SECRET|API_?KEY|CONTRASE[ÑN]A)[A-Z_]*\s*[=:]\s*\S{4,}")),
    ("DNI/NIE", re.compile(r"\b(?:\d{8}|[XYZ]\d{7})[A-HJ-NP-TV-Z]\b", re.IGNORECASE)),
    ("teléfono", re.compile(r"(?<![\d\w])(?:\+34[\s.-]?)?[6789](?:[\s.-]?\d){8}(?![\d\w])")),
    ("correo electrónico", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
]


def detectar(texto: str) -> list[str]:
    """Nombres de los tipos de dato sensible que aparecen en `texto`."""
    return [nombre for nombre, patron in PATRONES if patron.search(texto)]


def textos(valor) -> list[str]:
    """Todas las cadenas contenidas en un valor JSON (dict, lista o escalar)."""
    if isinstance(valor, str):
        return [valor]
    if isinstance(valor, dict):
        return [t for v in valor.values() for t in textos(v)]
    if isinstance(valor, list):
        return [t for v in valor for t in textos(v)]
    return []
