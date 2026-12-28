"""Texts the subcommands print. Their ``--help`` is in ``help.py``."""

MESSAGES = {
    "cli.yes": {"en": "yes", "es": "sí"},
    "cli.no": {"en": "no", "es": "no"},
    # --- sheet ---
    "cli.no_colors_detected": {
        "en": "No colors detected in {project}.",
        "es": "No se detectaron colores en {project}.",
    },
    "cli.ask_or_pass_color": {
        "en": "  → Ask which palette to use, or pass --color <hex>.",
        "es": "  → Preguntá qué paleta usar, o pasá --color <hex>.",
    },
    "cli.palettes_needed": {
        "en": "Palettes are needed: --project <path>, --color <hex>, --blend <A:B> or "
        "--palettes-file <json>.\n"
        "  logolith has no palettes of its own on purpose: color is part of the target "
        "project's branding.",
        "es": "Hacen falta paletas: --project <ruta>, --color <hex>, --blend <A:B> o "
        "--palettes-file <json>.\n"
        "  logolith no trae paletas propias a propósito: el color es branding del proyecto "
        "destino.",
    },
    "cli.too_many_variants": {
        "en": "There are {count} variants: too many to compare at once.\n"
        "  → Narrow them down with --font, --top or fewer --mode.",
        "es": "Son {count} variantes: demasiadas para comparar de una.\n"
        "  → Acotá con --font, --top o menos --mode.",
    },
    "cli.not_a_terminal": {
        "en": "This output is not a real terminal: the colors will not be visible.\n"
        "  → Run this same command in your terminal to choose.",
        "es": "Esta salida no es una terminal real: los colores no se van a ver.\n"
        "  → Corré este mismo comando en tu terminal para elegir.",
    },
    "cli.choose_by_number": {
        "en": "Choose by number (or by 'font + palette').",
        "es": "Elegí por número (o por 'fuente + paleta').",
    },
    "cli.manifest_written": {
        "en": "Variant mapping: {path}",
        "es": "Mapeo de variantes: {path}",
    },
    # --- preview and gen ---
    "cli.empty_colors": {
        "en": "--colors cannot be empty.",
        "es": "--colors no puede quedar vacío.",
    },
    "cli.logo_width": {
        "en": "logo width: {width} cols",
        "es": "ancho del logo: {width} cols",
    },
    "cli.simulated_width": {
        "en": "  ·  simulated terminal: {width} cols",
        "es": "  ·  terminal simulada: {width} cols",
    },
    "cli.logo_cropped": {
        "en": "  → cropped by overflow=ignore (it does not wrap into rows)",
        "es": "  → recortado por overflow=ignore (no se rompe en filas)",
    },
    "cli.logo_saved": {
        "en": "Logo saved to {path} (font: {font})",
        "es": "Logo guardado en {path} (fuente: {font})",
    },
    # --- eject ---
    "cli.python_only_options": {
        "en": "{options} cannot be used with --format {format}: Python only.",
        "es": "{options} no se puede usar con --format {format}: es solo para Python.",
    },
    "cli.package_needed": {
        "en": "the target Python package is needed.",
        "es": "hace falta el paquete Python destino.",
    },
    "cli.pick_needed": {
        "en": "--manifest needs --pick <n>: which of the variants.",
        "es": "Con --manifest hace falta --pick <n>: cuál de las variantes.",
    },
    "cli.wordmark_needed": {
        "en": "The WORDMARK is needed (or a --manifest to take it from).",
        "es": "Hace falta el WORDMARK (o un --manifest del que sacarlo).",
    },
    "cli.colors_needed": {
        "en": "--colors is needed (or --manifest + --pick).",
        "es": "Hace falta --colors (o --manifest + --pick).",
    },
    "cli.bash_mode_only": {
        "en": "Bash only supports the '{supported}' mode, one color per line; the chosen mode is "
        "'{mode}'.",
        "es": "Bash solo admite el modo '{supported}', un color por línea; el modo elegido es "
        "'{mode}'.",
    },
    "cli.art_written": {
        "en": "Versioned art in {path}",
        "es": "Arte versionado en {path}",
    },
    "cli.script_written": {"en": "Script written to {path}", "es": "Script escrito en {path}"},
    "cli.script_next": {
        "en": "  Still to do: load it with source, call print_logo ONCE at startup, and check that "
        "'logo.txt' is installed in the same directory.",
        "es": "  Falta: cargalo con source, llamá print_logo UNA vez al arrancar, y verificá que "
        "'logo.txt' se instale en el mismo directorio.",
    },
    "cli.module_written": {"en": "Module written to {path}", "es": "Módulo escrito en {path}"},
    "cli.module_next": {
        "en": "  Still to do: call render_logo() ONCE at startup, and check that '{resource}' "
        "ships in the installed package.",
        "es": "  Falta: llamá render_logo() UNA vez al arrancar, y verificá que '{resource}' viaje "
        "en el paquete instalado.",
    },
    "cli.file_written": {"en": "File written to {path}", "es": "Archivo escrito en {path}"},
    "cli.function_next": {
        "en": "  Still to do: call {function} ONCE at startup.",
        "es": "  Falta: llamá {function} UNA vez al arrancar.",
    },
    "cli.data_next": {
        "en": "  Still to do: read it from your program and print each span with its color. "
        "--readme-out writes the guide.",
        "es": "  Falta: leelo desde tu programa e imprimí cada tramo con su color. "
        "--readme-out escribe la guía.",
    },
    "cli.guide_written": {
        "en": "Integration guide in {path}",
        "es": "Guía de integración en {path}",
    },
    "cli.runtime_next": {
        "en": "  To change font and mode, declare logolith in the target project's optional extra "
        "'logo'. The logo and the palette work with rich alone.",
        "es": "  Para cambiar fuente y modo, declará logolith en el extra opcional 'logo' del "
        "proyecto destino. El logo y la paleta funcionan con solo rich.",
    },
    # --- fonts ---
    "cli.unknown_tier": {
        "en": "Unknown tier: {tier}. Options: {options}.",
        "es": "Tramo desconocido: {tier}. Opciones: {options}.",
    },
    "cli.preview_needs_text": {
        "en": "--preview needs the logo text: logolith fonts <text> --preview.",
        "es": "Con --preview hace falta el texto del logo: logolith fonts <texto> --preview.",
    },
    "cli.measuring": {
        "en": "measuring the full catalog…",
        "es": "midiendo el catálogo completo…",
    },
    "cli.no_results": {
        "en": "No results with those filters.",
        "es": "Ningún resultado con esos filtros.",
    },
    "cli.next_page": {"en": "Next: --page {number}", "es": "Siguiente: --page {number}"},
    "cli.tested_fonts": {
        "en": "Fonts tested in real CLIs:",
        "es": "Fuentes probadas en CLIs reales:",
    },
    "cli.fonts_total": {
        "en": "pyfiglet has {count} in total. With a text and --all they are all measured; "
        "--tier compact narrows them down.",
        "es": "pyfiglet tiene {count} en total. Con un texto y --all se miden todas; "
        "--tier compacta acota.",
    },
    "cli.limits": {
        "en": "limits: max={max_width}, narrow={narrow}",
        "es": "límites: max={max_width}, angosta={narrow}",
    },
    "cli.column_font": {"en": "font", "es": "fuente"},
    "cli.column_width": {"en": "width", "es": "ancho"},
    "cli.column_height": {"en": "height", "es": "alto"},
    "cli.column_tier": {"en": "tier", "es": "tramo"},
    "cli.shown_of": {
        "en": "{shown} of {total} — --top 0 shows them all, --tier narrows by tier.",
        "es": "{shown} de {total} — --top 0 las muestra todas, --tier acota por tramo.",
    },
    "cli.measured": {
        "en": "{count} fonts can be measured: {summary}.",
        "es": "{count} fuentes miden bien: {summary}.",
    },
    "cli.usable": {
        "en": "{count} usable — they fit in {max_width} columns, do not exceed {max_height} lines "
        "and draw a logo.",
        "es": "{count} usables — entran en {max_width} columnas, no pasan de {max_height} líneas y "
        "dibujan un logo.",
    },
    "cli.hidden": {
        "en": "{count} hidden because they draw nothing ({names}…): they return the text as is or "
        "encode it.",
        "es": "{count} ocultas por no dibujar nada ({names}…): devuelven el texto tal cual o lo "
        "codifican.",
    },
    "cli.recommendation": {
        "en": "→ Recommendation: [bold cyan]{font}[/bold cyan] ({why}).",
        "es": "→ Recomendación: [bold cyan]{font}[/bold cyan] ({why}).",
    },
    # --- palette ---
    "cli.ask_palette": {
        "en": "→ Ask which palette to use; do not inherit another project's.",
        "es": "→ Preguntá qué paleta usar; no heredes la de otro proyecto.",
    },
    "cli.colors_detected": {
        "en": "Colors detected in {project}",
        "es": "Colores detectados en {project}",
    },
    "cli.dominant_color": {"en": "Dominant color: {color}", "es": "Color dominante: {color}"},
    "cli.suggested_ramp": {"en": "Suggested ramp:  {ramp}", "es": "Rampa sugerida:  {ramp}"},
    "cli.try_it": {"en": "Try it:", "es": "Probala:"},
    "cli.palette_is_a_suggestion": {
        "en": "It is a suggestion: if there is a tie or it does not convince you, ask. The palette "
        "is the project's branding.",
        "es": "Es una sugerencia: si hay empate o no convence, preguntá. La paleta es branding del "
        "proyecto.",
    },
    # --- modes ---
    "cli.modes_title": {"en": "Gradient modes", "es": "Modos de gradiente"},
    "cli.column_mode": {"en": "mode", "es": "modo"},
    "cli.column_mode_effect": {"en": "what it does", "es": "qué hace"},
    "cli.default_mark": {"en": "(default)", "es": "(por defecto)"},
    "cli.modes_repeatable": {
        "en": "In 'sheet' they can be repeated: --mode horizontal --mode noise, or --mode all.",
        "es": "En 'sheet' son repetibles: --mode horizontal --mode noise, o --mode all.",
    },
    # --- language ---
    "language.current": {"en": "Language: {name} ({code})", "es": "Idioma: {name} ({code})"},
    "language.from_variable": {
        "en": "Set by {variable}.",
        "es": "Lo fija {variable}.",
    },
    "language.from_file": {"en": "Saved in {path}.", "es": "Guardado en {path}."},
    "language.from_system": {
        "en": "Taken from the system. To set it: logolith language <{codes}>",
        "es": "Tomado del sistema. Para fijarlo: logolith language <{codes}>",
    },
    "language.from_default": {
        "en": "Default. To set it: logolith language <{codes}>",
        "es": "Por defecto. Para fijarlo: logolith language <{codes}>",
    },
    "language.changed": {
        "en": "Language set to {name}, saved in {path}.",
        "es": "Idioma: {name}, guardado en {path}.",
    },
    "language.override_wins": {
        "en": "{variable} is set and takes precedence: the language will not change until you "
        "unset it.",
        "es": "{variable} está definida y tiene prioridad: el idioma no cambia hasta que la "
        "quites.",
    },
    "language.not_saved": {
        "en": "Could not save the language: {error}",
        "es": "No se pudo guardar el idioma: {error}",
    },
}
