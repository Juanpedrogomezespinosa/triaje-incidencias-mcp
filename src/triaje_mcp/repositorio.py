"""Acceso de solo lectura y confinado a los datos de entrada, y escritura confinada a salida/.

Solo son alcanzables `datos/agenda-api/` (código), `datos/ci/` (logs) e `incidencias.json`.
Cualquier otro fichero de `datos/` (p. ej. el de secretos) queda fuera por construcción.
"""
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

PATRON_ID = re.compile(r"(?i)^\s*(?:inc[\s_-]*)?0*(\d{1,3})\s*$")
EXCLUIDOS = {"__pycache__", ".pytest_cache"}


class FueraDeAlcance(ValueError):
    """La ruta pedida sale de la raíz permitida."""


def normalizar_id(valor: str) -> str | None:
    """«inc-2», «2» o «INC-002» → «INC-002». None si no tiene forma de id."""
    m = PATRON_ID.match(valor or "")
    return f"INC-{int(m.group(1)):03d}" if m else None


def _limpiar(ruta: str, prefijos: tuple[str, ...]) -> str:
    ruta = (ruta or "").strip().replace("\\", "/")
    while ruta.startswith("./"):
        ruta = ruta[2:]
    for prefijo in prefijos:
        if ruta.startswith(prefijo):
            return ruta[len(prefijo):]
    return ruta


def normalizar_ruta_codigo(ruta: str) -> str:
    """Admite «agenda/x.py», «agenda-api/agenda/x.py» o «datos/agenda-api/agenda/x.py»."""
    return _limpiar(ruta, ("datos/agenda-api/", "agenda-api/"))


def normalizar_log(nombre: str) -> str:
    """Admite «build-101.log», «ci/build-101.log», «build-101» o «101»."""
    nombre = _limpiar(nombre, ("datos/ci/", "ci/"))
    if nombre.isdigit():
        nombre = f"build-{nombre}"
    if nombre and not nombre.endswith(".log"):
        nombre += ".log"
    return nombre


def resolver(raiz: Path, relativa: str) -> Path:
    """Ruta absoluta de `relativa` dentro de `raiz`; FueraDeAlcance si intenta salir."""
    partes = relativa.split("/")
    if not relativa or relativa.startswith(("/", "~")) or ".." in partes or re.match(r"^[A-Za-z]:", relativa):
        raise FueraDeAlcance(relativa)
    destino = (raiz / relativa).resolve()
    if not destino.is_relative_to(raiz.resolve()):
        raise FueraDeAlcance(relativa)
    return destino


@dataclass(frozen=True)
class Repositorio:
    datos: Path
    salida: Path

    @classmethod
    def desde_entorno(cls) -> "Repositorio":
        base = Path(os.environ.get("TRIAJE_RAIZ") or Path.cwd())
        return cls(datos=base / os.environ.get("TRIAJE_DATOS", "datos"),
                   salida=base / os.environ.get("TRIAJE_SALIDA", "salida"))

    @property
    def codigo(self) -> Path:
        return self.datos / "agenda-api"

    @property
    def ci(self) -> Path:
        return self.datos / "ci"

    def incidencias(self) -> list[dict]:
        return json.loads((self.datos / "incidencias.json").read_text(encoding="utf-8"))

    def incidencia(self, id_: str) -> dict | None:
        return next((i for i in self.incidencias() if i["id"] == id_), None)

    def ficheros_codigo(self) -> list[str]:
        """Rutas relativas (posix) de todos los ficheros del repositorio de código."""
        return sorted(
            p.relative_to(self.codigo).as_posix()
            for p in self.codigo.rglob("*")
            if p.is_file() and not EXCLUIDOS.intersection(p.parts) and p.suffix != ".pyc"
        )

    def logs(self) -> list[str]:
        return sorted(p.name for p in self.ci.glob("*.log"))

    def guardar(self, id_: str, contenido: dict) -> Path:
        """Escribe salida/<id>.json de forma atómica."""
        self.salida.mkdir(parents=True, exist_ok=True)
        destino = resolver(self.salida, f"{id_}.json")
        temporal = destino.with_suffix(".json.tmp")
        temporal.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporal.replace(destino)
        return destino
