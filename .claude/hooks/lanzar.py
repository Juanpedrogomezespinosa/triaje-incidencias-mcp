"""Lanza un hook y hace que falle cerrado: `python3 lanzar.py <hook.py>`.

Claude Code trata cualquier código de salida distinto de 2 como «permitido». Si un hook no carga (sintaxis,
versión de Python, import roto) o revienta con una entrada inesperada, la protección se apagaría sin avisar.
Aquí cualquier error bloquea (código 2) y lo explica. Este fichero solo usa sintaxis compatible con Python 3.6+.
"""
import runpy
import sys
from pathlib import Path


def main():
    nombre = sys.argv[1] if len(sys.argv) > 1 else "?"
    try:
        runpy.run_path(str(Path(__file__).resolve().parent / nombre), run_name="__main__")
    except SystemExit as salida:
        return salida.code if salida.code in (0, 2) else 2
    except BaseException as error:  # noqa: BLE001: cualquier fallo del hook bloquea
        print("Acción bloqueada por precaución: el hook de protección «%s» ha fallado (%s: %s). "
              "Avisa a la persona para que lo revise; no intentes rodearlo." % (nombre, type(error).__name__, error),
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
