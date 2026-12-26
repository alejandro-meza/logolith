"""Logolith - generador de muestras de logos ASCII para CLIs de terminal.

La versión sale de la metadata del paquete instalado, no de una constante escrita
a mano: una sola fuente de verdad, imposible de desincronizar con pyproject.toml.
"""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _package_version

DISTRIBUTION_NAME = "logolith"

try:
    __version__ = _package_version(DISTRIBUTION_NAME)
except PackageNotFoundError:  # ejecución desde el source sin instalar el paquete
    __version__ = "0.0.0+source"

__all__ = ["DISTRIBUTION_NAME", "__version__"]
