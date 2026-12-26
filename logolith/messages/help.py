"""Translations of ``--help`` and of the usage errors Typer writes.

Commands declare their help in English, as Typer expects. ``HELP`` maps that exact
text to its translations; a text without an entry is shown in English.
"""

HELP = {
    "Show this message and exit.": {"es": "Muestra este mensaje y sale."},
    "ASCII logo sample sheets for terminal CLIs.": {
        "es": "Generador de muestras de logos ASCII para CLIs de terminal."
    },
    "Show the version and exit.": {"es": "Muestra la versión y sale."},
    # --- shared options ---
    "Logo text.": {"es": "Texto del logo."},
    "pyfiglet font.": {"es": "Fuente de pyfiglet."},
    "Gradient mode.": {"es": "Modo de gradiente."},
    "Seed of the 'noise' mode.": {"es": "Seed del modo 'noise'."},
    "Simulate NO_COLOR.": {"es": "Simula NO_COLOR."},
    "Simulate a terminal of N columns.": {"es": "Simula una terminal de N columnas."},
    # --- sheet ---
    "Print the font × palette × mode matrix, numbered so you can pick one.": {
        "es": "Imprime la matriz fuente × paleta × modo, numerada para elegir de una."
    },
    "Derive the palettes from the project's colors.": {
        "es": "Deriva las paletas de los colores del proyecto."
    },
    "Base color for a gradient. Repeatable.": {"es": "Color base para un gradiente. Repetible."},
    "Gradient between two colors. Repeatable.": {"es": "Gradiente entre dos colores. Repetible."},
    "JSON with curated palettes {name: {ramp, note}}.": {
        "es": "JSON con paletas curadas {nombre: {ramp, note}}."
    },
    "Gradient mode; repeatable. 'all' includes every mode.": {
        "es": "Modo de gradiente; repetible. 'all' los incluye todos."
    },
    "Limit to one font. Repeatable.": {"es": "Limitar a una fuente. Repetible."},
    "How many dominant colors to take from --project.": {
        "es": "Cuántos colores dominantes tomar de --project."
    },
    "Reverse the gradient: dark → light.": {"es": "Invertir el gradiente: oscuro → claro."},
    "Write the number → variant mapping, to resolve the choice later.": {
        "es": "Escribe el mapeo número → variante, para resolver la elección después."
    },
    # --- preview and gen ---
    "Render ONE specific variant, to confirm it before settling on it.": {
        "es": "Renderiza UNA variante concreta, para confirmarla antes de fijarla."
    },
    "Gradient stops separated by commas.": {"es": "Paradas del gradiente separadas por coma."},
    "The bare art, without color: the .txt to version in the project.": {
        "es": "El arte pelado, sin color: el .txt que se versiona en el proyecto."
    },
    "Path of the .txt to version (default: stdout).": {
        "es": "Ruta del .txt a versionar (por defecto: stdout)."
    },
    # --- eject ---
    "Generate the integration module or script, with the coloring already embedded.": {
        "es": "Genera el módulo o script de integración, con el coloreado ya incrustado."
    },
    "Logo text (not needed with --manifest).": {
        "es": "Texto del logo (no hace falta si se usa --manifest)."
    },
    "What to generate: a Python module with Rich or a Bash script.": {
        "es": "Qué genera: un módulo de Python con Rich o un script de Bash."
    },
    "Target Python package, for importlib.resources. Required except with --format bash.": {
        "es": "Paquete Python destino, para importlib.resources. Obligatorio salvo con "
        "--format bash."
    },
    "Manifest written by 'sheet'.": {"es": "Manifiesto escrito por 'sheet'."},
    "Number of the chosen variant in the manifest.": {
        "es": "Número de variante elegida dentro del manifiesto."
    },
    "Stops separated by commas (without --manifest).": {
        "es": "Paradas separadas por coma (si no se usa --manifest)."
    },
    "Path of the resource relative to the target package (default: logo/logo.txt).": {
        "es": "Ruta del recurso relativa al paquete destino (por defecto: logo/logo.txt)."
    },
    "Also write the art's .txt to this path.": {
        "es": "También escribe el .txt del arte en esta ruta."
    },
    "Path of the module or script (default: stdout).": {
        "es": "Ruta del módulo o script (por defecto: stdout)."
    },
    "Also write README.md with the integration guide.": {
        "es": "También escribe README.md con la guía de integración."
    },
    "Allow changing font and mode with logolith as an optional extra.": {
        "es": "Permite cambiar fuente y modo con logolith como extra opcional."
    },
    # --- fonts ---
    "List the fonts, or measure a text in each one and recommend.": {
        "es": "Lista las fuentes, o mide un texto en cada una y recomienda."
    },
    "If given, measure how much it takes up in each font.": {
        "es": "Si se indica, mide cuánto ocupa en cada fuente."
    },
    "Go through pyfiglet's ~570 fonts, not only the tested ones.": {
        "es": "Recorre las ~570 fuentes de pyfiglet, no solo las probadas."
    },
    "Measure only these. Repeatable.": {"es": "Medir solo estas. Repetible."},
    "Filter by tier: compact, medium, wide or oversized. Implies --all.": {
        "es": "Filtra por tramo: compacta, media, ancha o excesiva. Implica --all."
    },
    "Only fonts without characters outside ASCII.": {
        "es": "Solo fuentes sin caracteres fuera de ASCII."
    },
    "How many rows to show (25), or fonts per page with --preview (by default, those that fit "
    "in two rows of the terminal). 0 = all.": {
        "es": "Cuántas filas mostrar (25), o fuentes por página con --preview (por defecto, las "
        "que entran en dos filas de la terminal). 0 = todas."
    },
    "Draw the art of one catalog page instead of the table.": {
        "es": "Dibuja el arte de una página del catálogo en vez de la tabla."
    },
    "Page to draw with --preview, from 1.": {"es": "Página a dibujar con --preview, desde 1."},
    "Maximum terminal width.": {"es": "Ancho máximo de terminal."},
    "Target for narrow terminals.": {"es": "Objetivo para terminales angostas."},
    # --- palette, modes and language ---
    "Which colors a project already uses, so the logo inherits its identity.": {
        "es": "Qué colores usa ya un proyecto, para que el logo herede su identidad."
    },
    "Root path of the project to inspect.": {"es": "Ruta raíz del proyecto a inspeccionar."},
    "How many colors to rank.": {"es": "Cuántos colores rankear."},
    "The available gradient modes.": {"es": "Los modos de gradiente disponibles."},
    "Show or change the interface language.": {"es": "Muestra o cambia el idioma de la interfaz."},
    "Language to save.": {"es": "Idioma a guardar."},
    # --- skill ---
    "Manage the skill that teaches coding agents to use logolith.": {
        "es": "Gestiona la skill que les enseña a los agentes de código a usar logolith."
    },
    "Copy the skill to a project or to your user.": {
        "es": "Copia la skill a un proyecto o a tu usuario."
    },
    "Remove the installed skill.": {"es": "Quita la skill instalada."},
    "Show the state of the skill for your user and for the project.": {
        "es": "Muestra el estado de la skill para tu usuario y para el proyecto."
    },
    "Show where the packaged skill is.": {"es": "Muestra dónde está la skill empaquetada."},
    "The skill of one project.": {"es": "La skill de un proyecto."},
    "The skill of your user, for every project.": {
        "es": "La skill de tu usuario, para todos los proyectos."
    },
    "Project folder. Defaults to the current one.": {
        "es": "Carpeta del proyecto. Por defecto, la actual."
    },
    "Agent that will read the skill.": {"es": "Agente que va a leer la skill."},
    "Replace a skill edited by hand.": {"es": "Reemplaza una skill editada a mano."},
    "Remove a skill edited by hand.": {"es": "Quita una skill editada a mano."},
}

#: Fixed texts of Typer's help and errors, by the name of its constant.
TYPER_TEXTS = {
    "ARGUMENTS_PANEL_TITLE": {"es": "Argumentos"},
    "OPTIONS_PANEL_TITLE": {"es": "Opciones"},
    "COMMANDS_PANEL_TITLE": {"es": "Comandos"},
    "DEFAULT_STRING": {"es": "[por defecto: {}]"},
    "REQUIRED_LONG_STRING": {"es": "[obligatorio]"},
    "RICH_HELP": {"es": "Probá [blue]'{command_path} {help_option}'[/] para ver la ayuda."},
}

USAGE_PREFIX = {"en": "Usage: ", "es": "Uso: "}

#: Usage errors, recognized by their shape. Later patterns see the result of earlier ones.
USAGE_ERRORS = {
    "es": (
        (r"Missing argument (.+?)\.", r"Falta el argumento \1."),
        (r"Missing option (.+?)\.", r"Falta la opción \1."),
        (r"Missing command\.", r"Falta el comando."),
        (r"No such option: (\S+)", r"No existe la opción \1"),
        (r"\(Possible options: (.+)\)", r"(opciones parecidas: \1)"),
        (r"No such command (.+)\.", r"No existe el comando \1."),
        (r"Got unexpected extra arguments? \((.+)\)", r"Sobran argumentos (\1)"),
        (r"Option (.+?) requires an argument\.", r"La opción \1 necesita un valor."),
        (r"Option (.+?) does not take a value\.", r"La opción \1 no lleva valor."),
        (r"Invalid value for (.+?): ", r"Valor inválido para \1: "),
        (r"(.+) is not a valid integer\.", r"\1 no es un número entero válido."),
        (r"(.+) is not one of (.+)\.", r"\1 no es una de las opciones: \2."),
    ),
}
