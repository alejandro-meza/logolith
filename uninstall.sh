#!/usr/bin/env bash
#
# Desinstalador de logolith.
#
# logolith puede quedar instalado en cuatro lugares a la vez —pipx, uv tool, la
# Python del usuario y el entorno del repositorio— y cada uno se desinstala distinto.
# `pipx uninstall` no ve al de la Python del usuario, así que una instalación
# vieja puede seguir respondiendo en el PATH después de creer que se limpió
# todo. Este script los busca a los cuatro.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${SCRIPT_DIR}/.venv"
ASSUME_YES=false
ONLY=""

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
Uso: ./uninstall.sh [opciones]

Busca logolith en los cuatro lugares donde puede estar instalado y ofrece
desinstalarlo de todos.

Opciones:
  --venv-path RUTA  Buscar el entorno virtual en RUTA (default: ./.venv).
  --only TIPO       Actuar sólo sobre una: pipx, uv-tool, user-site o repo-venv.
  --check           Sólo informar qué hay instalado, sin tocar nada.
  --yes, -y         No pedir confirmación.
  --help, -h        Mostrar esta ayuda.

Sin --only actúa sobre TODO lo que encuentre, no sólo sobre --venv-path: sacar
logolith de la máquina es el caso para el que existe. Para acotarlo a una sola,
usá --only.

No se toca ningún logo ya exportado: los <paquete>/logo/ que logolith haya
escrito en otros proyectos son de esos proyectos, no de esta herramienta.
EOF
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --venv-path)
                [[ $# -ge 2 ]] || error "Falta la ruta después de --venv-path."
                VENV_DIR="$2"; shift 2 ;;
            --only)
                [[ $# -ge 2 ]] || error "Falta el tipo después de --only."
                case "$2" in
                    pipx|uv-tool|user-site|repo-venv) ONLY="$2" ;;
                    *) error "Tipo desconocido: $2. Usá pipx, uv-tool, user-site o repo-venv." ;;
                esac
                shift 2 ;;
            --check)
                report_installations "${VENV_DIR}" "${ONLY}" || true
                exit 0 ;;
            --yes|-y)
                ASSUME_YES=true; shift ;;
            --help|-h)
                usage; exit 0 ;;
            *)
                error "Opción desconocida: $1. Usá ./uninstall.sh --help." ;;
        esac
    done
}

confirm() {
    [[ "${ASSUME_YES}" == true ]] && return 0
    # Sin terminal no hay a quién preguntar, y desinstalar por omisión sería
    # peor que no hacer nada.
    if [[ ! -t 0 ]]; then
        error "Sin terminal interactiva. Volvé a ejecutar con --yes si es lo que querés."
    fi
    local respuesta
    read -r -p "¿Desinstalar todo lo listado? [y/N]: " respuesta
    [[ "${respuesta}" =~ ^[Yy]$ ]]
}

remove_pipx() {
    info "Desinstalando de pipx"
    pipx uninstall logolith >/dev/null 2>&1 || warn "pipx no pudo desinstalarlo."
}

remove_uv_tool() {
    info "Desinstalando de uv tool"
    if ! command -v uv >/dev/null 2>&1; then
        warn "uv no está en el PATH; con uv disponible, corré: uv tool uninstall logolith"
        return
    fi
    uv tool uninstall logolith >/dev/null 2>&1 || warn "uv no pudo desinstalarlo."
}

remove_user_site() {
    info "Desinstalando de la Python del usuario"
    # PEP 668 bloquea el desinstalado sin la bandera. Acá sólo levanta el
    # candado para tocar ~/.local, que es donde está: nada bajo /usr se modifica.
    local flags=()
    python3 -m pip uninstall --help 2>&1 | grep -q "break-system-packages" &&
        flags+=(--break-system-packages)
    python3 -m pip uninstall -y "${flags[@]}" logolith >/dev/null 2>&1 ||
        warn "pip no pudo desinstalarlo; revisá ~/.local/lib/python*/site-packages."
}

remove_repo_venv() {
    info "Borrando el entorno del repositorio: ${VENV_DIR}"
    rm -rf "${VENV_DIR}"
}

verify() {
    local restante
    restante="$(detect_installations "${VENV_DIR}" "${ONLY}")"
    if [[ -n "${restante}" ]]; then
        warn "Todavía queda algo instalado:"
        echo "${restante}" | while IFS='|' read -r _ etiqueta version ruta _; do
            echo "  ${etiqueta} ${version} en ${ruta}"
        done
        return
    fi
    if [[ -n "$(path_winner)" ]]; then
        warn "El comando sigue en el PATH: $(path_winner)"
        echo "  Si acabás de desinstalar, corré 'hash -r': bash cachea la ruta."
        return
    fi
    info "No queda ninguna instalación."
}

closing_notes() {
    echo
    echo "Lo que NO se tocó:"
    echo "  · Los <paquete>/logo/ exportados a otros proyectos. Son de esos"
    echo "    proyectos: su arte, su módulo y su guía siguen funcionando sin"
    echo "    logolith instalado."
    echo "  · Este repositorio, con su código y su historial."
    echo
    echo "Para volver a instalarlo:"
    echo "  ./install.sh --pipx --no-editable   # como herramienta"
    echo "  ./install.sh                        # para trabajar en logolith"
    echo
    echo "Si el comando sigue apareciendo, corré 'hash -r' en esta terminal."
}

main() {
    parse_args "$@"

    if ! report_installations "${VENV_DIR}" "${ONLY}"; then
        info "No hay nada que desinstalar."
        exit 0
    fi

    echo
    confirm || { info "Cancelado. No se desinstaló nada."; exit 0; }
    echo

    local lineas tipo
    lineas="$(detect_installations "${VENV_DIR}" "${ONLY}")"
    while IFS='|' read -r tipo _ _ _ _; do
        case "${tipo}" in
            pipx) remove_pipx ;;
            uv-tool) remove_uv_tool ;;
            user-site) remove_user_site ;;
            repo-venv) remove_repo_venv ;;
        esac
    done <<< "${lineas}"

    echo
    verify
    closing_notes
}

main "$@"
