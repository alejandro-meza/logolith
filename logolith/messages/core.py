"""Texts of the modules shared by the CLI and the wizard, errors included."""

MESSAGES = {
    # --- fonts ---
    "font.slant": {
        "en": "Clean italic. The most used in terminal CLIs.",
        "es": "Itálica limpia. La más usada en CLIs de terminal.",
    },
    "font.smblock": {
        "en": "Small blocks (▞▀▖). Compact: fits where slant does not.",
        "es": "Bloques pequeños (▞▀▖). Compacta: entra donde slant no.",
    },
    "font.standard": {
        "en": "Classic and readable. The one from traditional welcome banners.",
        "es": "Clásica y legible. La de los welcome banners de toda la vida.",
    },
    "font.not_found": {
        "en": "Font '{font}' not found.",
        "es": "Fuente '{font}' no encontrada.",
    },
    "tier.compact": {"en": "compact", "es": "compacta"},
    "tier.medium": {"en": "medium", "es": "media"},
    "tier.wide": {"en": "wide", "es": "ancha"},
    "tier.oversized": {"en": "oversized", "es": "excesiva"},
    "tier.compact.description": {
        "en": "fits in any terminal, even split into two panes",
        "es": "entra en cualquier terminal, incluso partida en dos paneles",
    },
    "tier.medium.description": {
        "en": "fits comfortably in a narrow terminal (60 cols)",
        "es": "entra cómoda en terminal angosta (60 cols)",
    },
    "tier.wide.description": {
        "en": "fits in 80 but not in a narrow terminal",
        "es": "entra en 80 pero no en angosta",
    },
    "tier.oversized.description": {
        "en": "does not fit in 80 columns: shorten the text or use initials",
        "es": "no entra en 80 columnas: acortá el texto o usá iniciales",
    },
    "art.page_out_of_range": {
        "en": "Page {number} does not exist: there are {pages}.",
        "es": "La página {number} no existe: hay {pages}.",
    },
    # --- font recommendation ---
    "recommend.none_exist": {
        "en": "None of the requested fonts exists.",
        "es": "Ninguna de las fuentes pedidas existe.",
    },
    "recommend.none_usable": {
        "en": "none of the {count} draws a usable logo: they return the text as is or exceed "
        "{max_height} lines",
        "es": "ninguna de las {count} dibuja un logo utilizable: devuelven el texto tal cual o "
        "pasan de {max_height} líneas",
    },
    "recommend.fits": {
        "en": "{width} of {narrow} cols",
        "es": "{width} de {narrow} cols",
    },
    "recommend.preferred": {
        "en": "; the most used style",
        "es": "; la estética más usada",
    },
    "recommend.smallest": {
        "en": ". The most compact that draws well is {font}, {width} cols",
        "es": ". La más compacta que dibuja bien es {font}, {width} cols",
    },
    "recommend.others": {
        "en": "; {count} fit in a narrow terminal",
        "es": "; {count} entran en angosta",
    },
    "recommend.only_wide": {
        "en": "{width} cols; fits in {max_width} but NOT in a narrow terminal — consider "
        "initials or a shorter text",
        "es": "{width} cols; entra en {max_width} pero NO en angosta — considerá iniciales o un "
        "texto más corto",
    },
    "recommend.none_fits": {
        "en": "no font fits in {max_width} cols: shorten the text or use initials",
        "es": "ninguna fuente entra en {max_width} cols: acortá el texto o usá iniciales",
    },
    # --- gradient modes ---
    "mode.zones": {
        "en": "Three fixed bands: left, center (8 columns), right.",
        "es": "Tres bandas fijas: izquierda, centro (8 columnas), derecha.",
    },
    "mode.horizontal": {
        "en": "Continuous gradient across the width: each column interpolates the ramp.",
        "es": "Gradiente continuo a lo ancho: cada columna interpola la rampa.",
    },
    "mode.vertical": {
        "en": "Continuous gradient from top to bottom: one color per line.",
        "es": "Gradiente continuo de arriba hacia abajo: un color por línea.",
    },
    "mode.diagonal": {
        "en": "Diagonal gradient: (x + y) normalized over the block.",
        "es": "Gradiente en diagonal: (x + y) normalizado sobre el bloque.",
    },
    "mode.noise": {
        "en": "Each character takes a random shade from the ramp.",
        "es": "Cada carácter toma un tono al azar de la rampa.",
    },
    "mode.unknown": {
        "en": "Unknown mode: {mode}. Options: {options}",
        "es": "Modo desconocido: {mode}. Opciones: {options}",
    },
    # --- palettes ---
    "palette.invalid_color": {
        "en": "Invalid color: {color!r} (expected '#rrggbb')",
        "es": "Color inválido: {color!r} (esperaba '#rrggbb')",
    },
    "palette.not_a_directory": {
        "en": "Not a directory: {path}",
        "es": "No es un directorio: {path}",
    },
    "palette.note_detected": {
        "en": "detected ×{hits} in the project",
        "es": "detectado ×{hits} en el proyecto",
    },
    "palette.note_given": {"en": "color given", "es": "color indicado"},
    "palette.note_blend": {"en": "blend of two colors", "es": "mezcla de dos colores"},
    "palette.blend_format": {
        "en": "A blend is written '#hexA:#hexB'; got: {spec!r}",
        "es": "Un blend se escribe '#hexA:#hexB'; recibí: {spec!r}",
    },
    "palette.blend_invalid": {
        "en": "Blend with an invalid color: {spec!r}",
        "es": "Blend con color inválido: {spec!r}",
    },
    "palette.file_missing": {"en": "Does not exist: {path}", "es": "No existe: {path}"},
    "palette.file_invalid_json": {
        "en": "Invalid JSON in {path}: {error}",
        "es": "JSON inválido en {path}: {error}",
    },
    "palette.file_not_object": {
        "en": "{path} must contain an object {{name: palette}}",
        "es": "{path} debe contener un objeto {{nombre: paleta}}",
    },
    "palette.entry_type": {
        "en": "Palette '{name}' must be a list or an object",
        "es": "La paleta '{name}' debe ser una lista o un objeto",
    },
    "palette.entry_length": {
        "en": "Palette '{name}' needs 3 colors (dark, medium, light), it has {count}",
        "es": "La paleta '{name}' necesita 3 colores (oscuro, medio, claro), tiene {count}",
    },
    "palette.empty": {
        "en": "At least one color is needed: the palette belongs to the target project.",
        "es": "Hace falta al menos un color: la paleta es del proyecto destino.",
    },
    # --- sample sheet and manifest ---
    "sheet.no_fonts": {
        "en": "At least one font is needed.",
        "es": "Hace falta al menos una fuente.",
    },
    "sheet.no_palettes": {
        "en": "Palettes are needed: --project, --color, --blend or --palettes-file.",
        "es": "Hacen falta paletas: --project, --color, --blend o --palettes-file.",
    },
    "sheet.unknown_modes": {
        "en": "Unknown mode(s): {modes}. Options: {options}, all",
        "es": "Modo(s) desconocido(s): {modes}. Opciones: {options}, all",
    },
    "sheet.variants.one": {"en": "{n} variant", "es": "{n} variante"},
    "sheet.variants.other": {"en": "{n} variants", "es": "{n} variantes"},
    "sheet.fonts.one": {"en": "{n} font", "es": "{n} fuente"},
    "sheet.fonts.other": {"en": "{n} fonts", "es": "{n} fuentes"},
    "sheet.palettes.one": {"en": "{n} palette", "es": "{n} paleta"},
    "sheet.palettes.other": {"en": "{n} palettes", "es": "{n} paletas"},
    "sheet.modes.one": {"en": "{n} mode", "es": "{n} modo"},
    "sheet.modes.other": {"en": "{n} modes", "es": "{n} modos"},
    "sheet.summary": {
        "en": "{variants} ({fonts} × {palettes} × {modes}), {direction} gradient.",
        "es": "{variants} ({fonts} × {palettes} × {modes}), gradiente {direction}.",
    },
    "sheet.dark_to_light": {"en": "dark → light", "es": "oscuro → claro"},
    "sheet.light_to_dark": {"en": "light → dark", "es": "claro → oscuro"},
    "sheet.font_page": {
        "en": "Fonts · page {number} of {pages} · {total} fonts",
        "es": "Fuentes · página {number} de {pages} · {total} fuentes",
    },
    "manifest.missing": {
        "en": "The manifest does not exist: {path}",
        "es": "No existe el manifiesto: {path}",
    },
    "manifest.invalid_json": {
        "en": "Invalid manifest {path}: {error}",
        "es": "Manifiesto inválido {path}: {error}",
    },
    "manifest.wrong_shape": {
        "en": "{path} does not have the shape of a logolith manifest",
        "es": "{path} no tiene la forma de un manifiesto de logolith",
    },
    "manifest.no_variant": {
        "en": "Variant {n} does not exist (there are {count}).",
        "es": "No existe la variante {n} (hay {count}).",
    },
    # --- exporting and runtime ---
    "scaffold.runtime_arguments": {
        "en": "The runtime module needs wordmark and font.",
        "es": "El módulo runtime requiere wordmark y font.",
    },
    "scaffold.blank": {
        "en": "The font draws nothing for that text.",
        "es": "La fuente no dibuja nada para ese texto.",
    },
    "runtime.empty_palette": {
        "en": "The palette cannot be empty: {colors!r}.",
        "es": "La paleta no puede estar vacía: {colors!r}.",
    },
    "runtime.font_not_loaded": {
        "en": "Could not load the font {font!r}.",
        "es": "No se pudo cargar la fuente {font!r}.",
    },
    "runtime.blank": {
        "en": "The font {font!r} draws nothing for {wordmark!r}.",
        "es": "La fuente {font!r} no dibuja nada para {wordmark!r}.",
    },
}
