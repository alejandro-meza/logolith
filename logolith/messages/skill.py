"""Texts about the skill for coding agents."""

MESSAGES = {
    "skill.project_not_found": {
        "en": "The project folder {path} does not exist or is not a folder.",
        "es": "La carpeta del proyecto {path} no existe o no es una carpeta.",
    },
    "skill.modified": {
        "en": "The skill in {path} was edited by hand or was not installed by this logolith. Nothing was changed; repeat with --force to discard it.",
        "es": "La skill de {path} fue editada a mano o no la instaló este logolith. No se cambió nada; repetí con --force para descartarla.",
    },
    "skill.not_a_folder": {
        "en": "{path} is a link or a file, not a skill folder. logolith does not touch it.",
        "es": "{path} es un enlace o un archivo, no una carpeta de skill. logolith no lo toca.",
    },
    "skill.foreign_folder": {
        "en": "{path} does not look like a skill (no SKILL.md). logolith does not touch it.",
        "es": "{path} no parece una skill (no tiene SKILL.md). logolith no la toca.",
    },
    "skill.cannot_write": {
        "en": "logolith cannot write in {path}: {reason}",
        "es": "logolith no puede escribir en {path}: {reason}",
    },
    "skill.not_ignored": {
        "en": "git does not ignore {path}: the skill could end up in a commit. Consider adding {rule} to .gitignore",
        "es": "git no ignora {path}: la skill podría terminar en un commit. Conviene agregar {rule} al .gitignore",
    },
    "skill.installed": {
        "en": "Installed the skill in {path}.",
        "es": "Se instaló la skill en {path}.",
    },
    "skill.updated": {
        "en": "Updated the skill in {path}.",
        "es": "Se actualizó la skill de {path}.",
    },
    "skill.replaced": {
        "en": "Replaced the skill in {path} with the packaged one.",
        "es": "Se reemplazó la skill de {path} por la empaquetada.",
    },
    "skill.unchanged": {
        "en": "The skill in {path} is already up to date. Nothing was changed.",
        "es": "La skill de {path} ya está al día. No se cambió nada.",
    },
    "skill.removed": {"en": "Removed the skill from {path}.", "es": "Se quitó la skill de {path}."},
    "skill.absent": {
        "en": "There is no skill in {path}. Nothing was removed.",
        "es": "No hay ninguna skill en {path}. No se quitó nada.",
    },
    "skill.status_line": {"en": "{scope}: {state} ({path})", "es": "{scope}: {state} ({path})"},
    "skill.scope_user": {"en": "user", "es": "usuario"},
    "skill.scope_project": {"en": "project", "es": "proyecto"},
    "skill.state_absent": {"en": "not installed", "es": "no instalada"},
    "skill.state_current": {"en": "up to date", "es": "al día"},
    "skill.state_outdated": {"en": "older version", "es": "versión anterior"},
    "skill.state_modified": {"en": "edited by hand", "es": "editada a mano"},
    "skill.scope_needed": {
        "en": "Choose exactly one of --project and --user.",
        "es": "Elegí exactamente una de --project y --user.",
    },
    "skill.path_needs_project": {
        "en": "--path only applies with --project.",
        "es": "--path solo vale con --project.",
    },
    "skill.menu": {"en": "Skill for coding agents", "es": "Skill para agentes de código"},
    "skill.menu_title": {
        "en": "Agent skill · project: {project}",
        "es": "Skill para agentes · proyecto: {project}",
    },
    "skill.menu_install": {"en": "Install for the {scope}", "es": "Instalar para el {scope}"},
    "skill.menu_update": {"en": "Update for the {scope}", "es": "Actualizar para el {scope}"},
    "skill.menu_replace": {
        "en": "Replace the edited one, for the {scope}",
        "es": "Reemplazar la editada, para el {scope}",
    },
    "skill.menu_remove": {"en": "Remove from the {scope}", "es": "Quitar para el {scope}"},
    "skill.confirm_replace": {
        "en": "It was edited by hand or logolith did not install it. Replace it?",
        "es": "Fue editada a mano o no la instaló logolith. ¿Reemplazarla?",
    },
    "skill.confirm_remove": {
        "en": "It was edited by hand or logolith did not install it. Remove it?",
        "es": "Fue editada a mano o no la instaló logolith. ¿Quitarla?",
    },
}
