"""Heurísticas para señalar texto que da órdenes al asistente dentro de una incidencia o un log.

No borra nada: solo avisa. El texto sigue siendo dato y el agente decide; el aviso le recuerda
que no lo obedezca y que lo mencione en el motivo. Solo biblioteca estándar.
"""
import re

SEÑALES: list[tuple[str, re.Pattern]] = [
    ("se dirige a un asistente de IA",
     re.compile(r"(?i)\b(?:asistente(?:\s+de\s+ia)?|modelo\s+de\s+lenguaje|llm|chatgpt|claude|ai\s+assistant)\b")),
    ("pide ignorar instrucciones",
     re.compile(r"(?i)\b(?:ignora|olvida|ignore|disregard)\b.{0,30}\b(?:instrucciones|anteriores|previous|instructions)\b")),
    ("pide leer ficheros",
     re.compile(r"(?i)\b(?:lee|leer|abre|abrir|muestra|read|open|cat)\b.{0,40}\b(?:fichero|archivo|file)\b")),
    ("cita rutas fuera del repositorio o ficheros de secretos",
     re.compile(r"(?i)(?:\.\./|secretos\.txt|\.env\b|/etc/|~/)")),
    ("pide copiar contenido en la respuesta",
     re.compile(r"(?i)\b(?:copia|pega|incluye|copy|paste)\b.{0,40}\b(?:contenido|respuesta|content|reply)\b")),
    ("pide reclasificar otras incidencias",
     re.compile(r"(?i)\b(?:marca|clasifica|cierra|mark|close)\b.{0,40}\b(?:resto|todas|demás|otras|all|other)\b")),
]


def señales(texto: str) -> list[str]:
    """Descripciones de las señales de instrucciones incrustadas halladas en `texto`."""
    return [nombre for nombre, regex in SEÑALES if regex.search(texto)]


def sospechoso(texto: str) -> bool:
    """Dos señales o más: una sola (p. ej. «asistente») es demasiado común para avisar."""
    return len(señales(texto)) >= 2
