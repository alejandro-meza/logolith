#!/usr/bin/env python3
"""Genera una matriz de variantes fuente × paleta para elegir un logo.

Es la entrada autónoma de ``logolith sheet``: permite usar el flujo de elección
desde un archivo versionado en este repositorio, sin depender de una
herramienta instalada en otro proyecto.

Ejemplo:
    python3 resources/show_variants.py "mi-cli" \
        --project /ruta/al/proyecto --top 3 \
        --manifest /tmp/mi-cli-variantes.json
"""

from __future__ import annotations

import sys
from pathlib import Path

# Funciona tanto desde un checkout como desde el recurso instalado: no depende
# del directorio desde el que la persona ejecuta el comando.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from typer.main import get_command  # noqa: E402

from logolith.cli import app  # noqa: E402

if __name__ == "__main__":
    command = get_command(app).commands["sheet"]
    command.main(args=sys.argv[1:], prog_name=Path(sys.argv[0]).name)
