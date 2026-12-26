#!/usr/bin/env bash
#
# Detector de instalaciones de logolith. Se incluye con `source`; no ejecuta
# nada por sí solo.
#
# Existe porque logolith puede estar instalado en cuatro lugares a la vez y cada
# uno se consulta con una herramienta distinta: `pipx list`, `uv tool list`,
# `pip list` y un vistazo al directorio del repositorio. Cuando se superponen, el que responde
# en el PATH puede no ser el que uno cree, y las versiones pueden discrepar.
#
# Formato de cada línea que emite `detect_installations`:
#
#   tipo|etiqueta|version|ruta|detalle
#
# `version` es lo que reporta el propio ejecutable, no la metadata: es lo que
# la persona va a ver al correr el comando.

# --- helpers -------------------------------------------------------------------

# La versión que reporta un ejecutable, o "?" si no se puede averiguar.
_reported_version() {
    local binary="$1"
    [[ -x "${binary}" ]] || { echo "?"; return; }
    # Desde /tmp: parado en el repositorio, `import logolith` encontraría la
    # copia del árbol en el cwd en vez de la instalada.
    local salida
    salida=$(cd /tmp && "${binary}" --version 2>/dev/null) || { echo "?"; return; }
    salida="${salida##* }"
    # `logolith --version` imprime "logolith vX.Y.Z"; el dist-info no lleva la
    # "v". Se normaliza para poder comparar dos instalaciones de un vistazo.
    echo "${salida#v}"
}

# --- las cuatro ubicaciones posibles -------------------------------------------

# pipx: el comando global, con sus dependencias aisladas.
_detect_pipx() {
    command -v pipx >/dev/null 2>&1 || return 0
    local venv="${HOME}/.local/share/pipx/venvs/logolith"
    [[ -d "${venv}" ]] || return 0

    local binary="${venv}/bin/logolith"
    local detalle="copia propia"
    # Un editable deja un .pth que apunta al árbol de origen.
    if compgen -G "${venv}/lib/python*/site-packages/__editable__*logolith*" >/dev/null 2>&1; then
        detalle="editable: apunta a un repositorio"
    fi
    echo "pipx|pipx (comando global)|$(_reported_version "${binary}")|${venv}|${detalle}"
}

# uv tool: an isolated global command, like pipx, but in a directory of its own.
# Detected by path instead of `uv tool list`, so it shows up even without uv in
# the PATH. The lookup order is uv's: UV_TOOL_DIR, XDG_DATA_HOME, ~/.local/share.
_detect_uv_tool() {
    local tools="${UV_TOOL_DIR:-${XDG_DATA_HOME:-${HOME}/.local/share}/uv/tools}"
    local venv="${tools}/logolith"
    [[ -x "${venv}/bin/logolith" ]] || return 0

    local detail="copia propia"
    if compgen -G "${venv}/lib/python*/site-packages/__editable__*logolith*" >/dev/null 2>&1; then
        detail="editable: apunta a un repositorio"
    fi
    echo "uv-tool|uv tool (comando global)|$(_reported_version "${venv}/bin/logolith")|${venv}|${detail}"
}

# Python del usuario: el modo que PEP 668 desaconseja y que sobrevive a
# `pipx uninstall`, porque ninguna de las dos herramientas conoce a la otra.
_detect_user_site() {
    local dir dist_info detalle version
    for dir in "${HOME}"/.local/lib/python*/site-packages; do
        [[ -d "${dir}" ]] || continue
        for dist_info in "${dir}"/logolith-*.dist-info; do
            [[ -d "${dist_info}" ]] || continue
            detalle="copia propia"
            if compgen -G "${dir}/__editable__*logolith*" >/dev/null 2>&1; then
                detalle="editable: apunta a un repositorio"
            fi
            version="$(basename "${dist_info}")"
            version="${version#logolith-}"
            version="${version%.dist-info}"
            echo "user-site|Python del usuario|${version}|${dir}|${detalle}"
        done
    done
}

# El entorno de desarrollo del repositorio.
_detect_repo_venv() {
    local venv="${1:-}"
    [[ -n "${venv}" && -x "${venv}/bin/logolith" ]] || return 0
    echo "repo-venv|entorno del repositorio|$(_reported_version "${venv}/bin/logolith")|${venv}|para trabajar sobre logolith"
}

# --- API -----------------------------------------------------------------------

# Emite una línea por instalación encontrada. Sin salida = no hay ninguna.
# El segundo argumento, opcional, acota a un solo tipo.
detect_installations() {
    local venv_dir="${1:-}" solo="${2:-}"
    {
        _detect_pipx
        _detect_uv_tool
        _detect_user_site
        _detect_repo_venv "${venv_dir}"
    } | if [[ -n "${solo}" ]]; then grep "^${solo}|" || true; else cat; fi
}

# Qué ejecutable responde hoy en el PATH, si hay alguno.
path_winner() {
    command -v logolith 2>/dev/null || true
}

# Imprime el informe. Devuelve 1 si no hay ninguna instalación.
report_installations() {
    local venv_dir="${1:-}" solo="${2:-}"
    local lineas encontradas=0 tipo etiqueta version ruta detalle ganador

    lineas="$(detect_installations "${venv_dir}" "${solo}")"

    echo "Instalaciones de logolith:"
    echo
    while IFS='|' read -r tipo etiqueta version ruta detalle; do
        [[ -n "${tipo}" ]] || continue
        encontradas=$((encontradas + 1))
        printf "  %-26s %-32s %s\n" "${etiqueta}" "${version}" "${ruta}"
        printf "  %-26s %s\n" "" "${detalle}"
    done <<< "${lineas}"

    if [[ ${encontradas} -eq 0 ]]; then
        echo "  (ninguna)"
        echo
        return 1
    fi

    echo
    ganador="$(path_winner)"
    if [[ -n "${ganador}" ]]; then
        echo "  En el PATH responde: ${ganador}"
        if [[ -n "${VIRTUAL_ENV:-}" ]]; then
            echo "  Con el entorno ${VIRTUAL_ENV} activado, que tiene prioridad."
        fi
    else
        echo "  Ninguna responde en el PATH."
    fi

    if [[ ${encontradas} -gt 1 ]]; then
        echo
        echo "  Hay más de una instalación. Conviven sin romperse, pero el PATH"
        echo "  elige una sola y puede no ser la que estás editando."
    fi
    return 0
}
