"""Texts of the wizard."""

MESSAGES = {
    "color.red": {"en": "Red", "es": "Rojo"},
    "color.orange": {"en": "Orange", "es": "Naranja"},
    "color.amber": {"en": "Amber", "es": "Ámbar"},
    "color.yellow": {"en": "Yellow", "es": "Amarillo"},
    "color.green": {"en": "Green", "es": "Verde"},
    "color.teal": {"en": "Teal", "es": "Turquesa"},
    "color.cyan": {"en": "Cyan", "es": "Cian"},
    "color.blue": {"en": "Blue", "es": "Azul"},
    "color.indigo": {"en": "Indigo", "es": "Índigo"},
    "color.violet": {"en": "Violet", "es": "Violeta"},
    "color.pink": {"en": "Pink", "es": "Rosa"},
    "color.gray": {"en": "Gray", "es": "Gris"},
    "wizard.title": {
        "en": "· guided ASCII logo generation",
        "es": "· generación asistida de logos ASCII",
    },
    "wizard.no_questionary": {
        "en": "[red]questionary is missing.[/red] Reinstall with `./install.sh`.",
        "es": "[red]Falta questionary.[/red] Reinstalá con `./install.sh`.",
    },
    "wizard.back": {"en": "← Back", "es": "← Volver"},
    "wizard.back_to_text": {"en": "← Back to the text", "es": "← Volver al texto"},
    "wizard.back_to_fonts": {"en": "← Back to the fonts", "es": "← Volver a las fuentes"},
    "wizard.back_to_font": {"en": "← Back to the font", "es": "← Volver a la fuente"},
    "wizard.cancelled": {
        "en": "Cancelled. Nothing was exported.",
        "es": "Cancelado. No se exportó nada.",
    },
    "wizard.logo_text": {"en": "Logo text", "es": "Texto del logo"},
    # Both languages on purpose: it is for whoever cannot read the current one.
    "wizard.options_hint": {
        "en": "(Ctrl+O: options, language / idioma)",
        "es": "(Ctrl+O: opciones, idioma / language)",
    },
    "wizard.options": {"en": "Options", "es": "Opciones"},
    "wizard.language": {"en": "Language", "es": "Idioma"},
    # --- fonts ---
    "wizard.measuring": {"en": "Measuring the catalog…", "es": "Midiendo el catálogo…"},
    "wizard.choose_font": {"en": "Choose the font", "es": "Elegí la fuente"},
    "wizard.page_keys": {"en": "(← → change page)", "es": "(← → cambian de página)"},
    "wizard.next_page": {"en": "Next page →", "es": "Página siguiente →"},
    "wizard.previous_page": {"en": "← Previous page", "es": "← Página anterior"},
    "wizard.first_page": {"en": "Back to page 1", "es": "Volver a la página 1"},
    "wizard.filter_tier": {"en": "Filter by tier…", "es": "Filtrar por tramo…"},
    "wizard.filter_title": {"en": "Filter the catalog", "es": "Filtrar el catálogo"},
    "wizard.ascii_only": {"en": "ASCII only: {state}", "es": "Solo ASCII: {state}"},
    "wizard.all_tiers": {"en": "All tiers ({count})", "es": "Todos los tramos ({count})"},
    "wizard.no_fonts": {
        "en": "No font matches those filters.",
        "es": "Ninguna fuente cumple esos filtros.",
    },
    # --- colors ---
    "wizard.reference_palette": {
        "en": "Reference palette · pick a sample or type another hex",
        "es": "Paleta de referencia · elegí una muestra o escribí otro hex",
    },
    "wizard.other_color": {
        "en": "Type another color (#rrggbb)",
        "es": "Escribir otro color (#rrggbb)",
    },
    "wizard.custom_color": {
        "en": "Custom color (#rrggbb)",
        "es": "Color personalizado (#rrggbb)",
    },
    "wizard.stop_base": {"en": "Base color (#rrggbb)", "es": "Color base (#rrggbb)"},
    "wizard.stop_first": {"en": "First color (#rrggbb)", "es": "Primer color (#rrggbb)"},
    "wizard.stop_second": {"en": "Second color (#rrggbb)", "es": "Segundo color (#rrggbb)"},
    "wizard.stop_dark": {"en": "Dark color (#rrggbb)", "es": "Color oscuro (#rrggbb)"},
    "wizard.stop_medium": {"en": "Medium color (#rrggbb)", "es": "Color medio (#rrggbb)"},
    "wizard.stop_light": {"en": "Light color (#rrggbb)", "es": "Color claro (#rrggbb)"},
    "wizard.how_many_colors": {
        "en": "How many colors do you want to define?",
        "es": "¿Cuántos colores querés definir?",
    },
    "wizard.one_color": {
        "en": "1 · a base color; logolith derives dark, medium and light",
        "es": "1 · un color base; logolith deriva oscuro, medio y claro",
    },
    "wizard.two_colors": {
        "en": "2 · blend of two colors",
        "es": "2 · mezcla entre dos colores",
    },
    "wizard.three_colors": {
        "en": "3 · exact ramp: dark, medium and light",
        "es": "3 · rampa exacta: oscuro, medio y claro",
    },
    "wizard.one_to_three_colors": {
        "en": "Choose between one and three colors.",
        "es": "Elegí entre uno y tres colores.",
    },
    "wizard.invalid_color": {
        "en": "[red]Could not use that color.[/red] {error}",
        "es": "[red]No se puede usar ese color.[/red] {error}",
    },
    # --- mode, direction and seed ---
    "wizard.ramp_preview": {"en": "Ramp preview", "es": "Previsualización de la rampa"},
    "wizard.mode_preview": {"en": "Mode preview", "es": "Previsualización de modos"},
    "wizard.direction_preview": {
        "en": "Direction preview",
        "es": "Previsualización de orientación",
    },
    "wizard.preview": {"en": "Preview", "es": "Previsualización"},
    "wizard.gradient_mode": {"en": "Gradient mode", "es": "Modo de gradiente"},
    "wizard.gradient_direction": {
        "en": "Gradient direction",
        "es": "Orientación del gradiente",
    },
    "wizard.light_to_dark": {"en": "Light → dark", "es": "Claro → oscuro"},
    "wizard.dark_to_light": {"en": "Dark → light", "es": "Oscuro → claro"},
    "wizard.summary": {
        "en": "Font: {font} · mode: {mode} · direction: {direction}",
        "es": "Fuente: {font} · modo: {mode} · sentido: {direction}",
    },
    "wizard.seed_title": {
        "en": "Seed for the noise mode",
        "es": "Seed para el modo noise",
    },
    "wizard.seed_keep": {"en": "Use seed {seed}", "es": "Usar la seed {seed}"},
    "wizard.seed_other": {"en": "Type another seed", "es": "Escribir otra seed"},
    "wizard.seed_input": {"en": "Seed (integer)", "es": "Seed (número entero)"},
    "wizard.seed_invalid": {
        "en": "The seed must be an integer.",
        "es": "La seed debe ser un número entero.",
    },
    # --- exporting ---
    "wizard.next_step": {"en": "Next step", "es": "Siguiente paso"},
    "wizard.export": {
        "en": "Export the art and the integration module",
        "es": "Exportar el arte y el módulo de integración",
    },
    "wizard.cancel": {"en": "Cancel without exporting", "es": "Cancelar sin exportar"},
    "wizard.target_repository": {
        "en": "Target repository: {root}",
        "es": "Repositorio destino: {root}",
    },
    "wizard.which_package": {
        "en": "Which package to export to?",
        "es": "¿En qué paquete exportar?",
    },
    "wizard.manual_target": {
        "en": "Enter the package and directory by hand",
        "es": "Indicar paquete y directorio manualmente",
    },
    "wizard.package_name": {
        "en": "Importable name of the package",
        "es": "Nombre importable del paquete",
    },
    "wizard.package_directory": {
        "en": "Package directory inside the repo",
        "es": "Directorio del paquete dentro del repo",
    },
    "wizard.target_outside": {
        "en": "The target must be inside the current repository.",
        "es": "El destino debe estar dentro del repositorio actual.",
    },
    "wizard.output_outside": {
        "en": "The output must stay inside the current repository.",
        "es": "La salida debe quedar dentro del repositorio actual.",
    },
    "wizard.confirm_export": {
        "en": "Export {resource}, {module} and {guide}?",
        "es": "¿Exportar {resource}, {module} y {guide}?",
    },
    "wizard.confirm_hint": {
        "en": "(y = yes, n = no · Enter = no) ",
        "es": "(y = sí, n = no · Enter = no) ",
    },
}
