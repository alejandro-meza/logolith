#!/usr/bin/env bash
#
# Instalador de logolith para desarrollo local.
#
# Usa un entorno virtual dentro del repositorio para no depender de la Python
# administrada por el sistema (PEP 668) ni requerir --break-system-packages.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${SCRIPT_DIR}/.venv"
EDITABLE=true
WITH_DEV=true
USE_PIPX=false
ONLY_CHECK=false

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info() { echo -e "${GREEN}[INFO]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1" >&2; exit 1; }

# shellcheck source=scripts/detect-installs.sh
source "${SCRIPT_DIR}/scripts/detect-installs.sh"

usage() {
    cat <<EOF
Uso: ./install.sh [opciones]

Instala logolith en un entorno virtual local (por defecto: ./.venv).

Opciones:
  --venv-path RUTA  Crear o reutilizar el entorno virtual en RUTA.
  --no-dev          No instalar las dependencias de desarrollo (pytest, ruff).
  --no-editable     Instalar el paquete normal en vez de editable.
  --pipx            Instalar el comando en el PATH del usuario con pipx.
  --check           Informar dónde está instalado logolith y salir.
  --help, -h        Mostrar esta ayuda.

Después de instalar:
  . .venv/bin/activate
  logolith

También se puede usar sin activar el entorno:
  .venv/bin/logolith

Para invocarlo desde cualquier repositorio:
  ./install.sh --pipx
EOF
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --venv-path)
                [[ $# -ge 2 ]] || error "Falta la ruta después de --venv-path."
                VENV_DIR="$2"
                shift 2
                ;;
            --no-dev)
                WITH_DEV=false
                shift
                ;;
            --no-editable)
                EDITABLE=false
                shift
                ;;
            --pipx)
                USE_PIPX=true
                shift
                ;;
            --check)
                ONLY_CHECK=true
                shift
                ;;
            --help|-h)
                usage
                exit 0
                ;;
            *)
                error "Opción desconocida: $1. Usá ./install.sh --help."
                ;;
        esac
    done
}

# Una instalación previa en otro lugar no rompe nada, pero decide quién
# responde en el PATH. Enterarse después cuesta caro.
warn_about_existing() {
    local previas
    previas="$(detect_installations "${VENV_DIR}")"
    [[ -n "${previas}" ]] || return 0
    warn "Ya hay logolith instalado en otro lugar:"
    echo "${previas}" | while IFS='|' read -r _ etiqueta version ruta _; do
        [[ -n "${etiqueta}" ]] || continue
        echo "         ${etiqueta} ${version} — ${ruta}"
    done
    echo "         Conviven, pero el PATH elige una. Detalle: ./install.sh --check"
}

ensure_python() {
    command -v python3 >/dev/null 2>&1 || error "Python 3 no está disponible."
    info "Python detectado: $(python3 --version)"
}

create_venv() {
    if [[ -x "${VENV_DIR}/bin/python" ]]; then
        info "Reutilizando entorno virtual: ${VENV_DIR}"
        return
    fi

    info "Creando entorno virtual: ${VENV_DIR}"
    if ! python3 -m venv "${VENV_DIR}"; then
        error "No se pudo crear el entorno. En Debian/Ubuntu instalá python3-venv o python3-full."
    fi
}

install_package() {
    local target="."
    [[ "${WITH_DEV}" == true ]] && target=".[dev]"
    local pip_args=(install)
    [[ "${EDITABLE}" == true ]] && pip_args+=(-e)
    pip_args+=("${target}")

    if [[ "${WITH_DEV}" == true ]]; then
        info "Instalando logolith con herramientas de desarrollo..."
    else
        info "Instalando logolith..."
    fi
    (
        cd "${SCRIPT_DIR}"
        "${VENV_DIR}/bin/python" -m pip "${pip_args[@]}"
    )
}

install_with_pipx() {
    command -v pipx >/dev/null 2>&1 || error "pipx no está disponible. Instalalo y volvé a ejecutar ./install.sh --pipx."
    info "Instalando logolith con pipx para usarlo desde cualquier repositorio..."
    local pipx_args=(install --force)
    [[ "${EDITABLE}" == true ]] && pipx_args+=(--editable)
    pipx_args+=("${SCRIPT_DIR}")
    pipx "${pipx_args[@]}"
}

verify_installation() {
    info "Verificando instalación"
    "${VENV_DIR}/bin/python" -m logolith --help >/dev/null
    echo -e "  ${GREEN}✓${NC} python -m logolith"
    echo -e "  ${GREEN}✓${NC} ${VENV_DIR}/bin/logolith"
    # La versión sale del tag de git y se calcula al instalar, así que es la
    # forma de confirmar qué commit quedó instalado recién.
    echo -e "  ${GREEN}✓${NC} $("${VENV_DIR}/bin/logolith" --version)"
}

verify_pipx_installation() {
    info "Verificando instalación global de usuario"
    pipx runpip logolith show logolith >/dev/null
    echo -e "  ${GREEN}✓${NC} pipx instaló logolith"
    echo -e "  ${GREEN}✓${NC} comando disponible como: logolith"
    echo -e "  ${GREEN}✓${NC} $(logolith --version)"
}

next_steps() {
    echo
    info "Instalación completada"
    echo
    echo "Para usar logolith en este shell:"
    echo "  . \"${VENV_DIR}/bin/activate\""
    echo
    echo "Primeros comandos:"
    echo "  logolith"
    echo "  logolith sheet \"mi-cli\" --color \"#2563eb\" --font slant"
    if [[ "${WITH_DEV}" == true ]]; then
        echo "  python -m pytest tests/ -q"
    else
        warn "pytest no se instaló; ejecutá sin --no-dev para contar con la suite."
    fi
}

pipx_next_steps() {
    echo
    info "Instalación global de usuario completada"
    echo
    echo "Desde cualquier repositorio Python:"
    echo "  cd /ruta/al/repositorio"
    echo "  logolith"
    echo
    echo "El asistente detectará paquetes del repo y propondrá escribir:"
    echo "  <paquete>/logo/logo.txt"
    echo "  <paquete>/logo/__init__.py"
    echo "  <paquete>/logo/README.md"
    echo
    echo "Para desinstalar: pipx uninstall logolith"
}

main() {
    parse_args "$@"

    if [[ "${ONLY_CHECK}" == true ]]; then
        report_installations "${VENV_DIR}" || true
        return
    fi

    ensure_python
    warn_about_existing
    if [[ "${USE_PIPX}" == true ]]; then
        install_with_pipx
        verify_pipx_installation
        pipx_next_steps
        return
    fi
    create_venv
    install_package
    verify_installation
    next_steps
}

main "$@"
