"""Tests de logolith.

El más importante es `test_generated_module_renders_like_the_sheet`: es el que
sostiene la promesa del proyecto —lo que se ve en la hoja de contactos es lo que
el CLI destino va a imprimir— y el único que se rompería si alguien duplicara el
coloreado en vez de incrustarlo desde `colorize`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

import logolith
from logolith import art, colorize, scaffold, sheet, wizard
from logolith import palettes as palettes_mod
from logolith.cli import app
from logolith.logo import display_logo
from logolith.palettes import Palette, PaletteError
from logolith.sheet import SheetError

runner = CliRunner()


# --- versión --------------------------------------------------------------------


def test_version_comes_from_package_metadata():
    """Una sola fuente de verdad: nunca una constante escrita a mano."""
    assert logolith.__version__
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert logolith.__version__ in result.stdout


def test_logolith_uses_its_generated_versioned_logo():
    assert display_logo() == art.render("logolith", "dos_rebel") + "\n"


# --- arte -----------------------------------------------------------------------


def test_render_pads_every_line_to_equal_width():
    """El coloreado por posición se desfasa si las líneas no miden lo mismo."""
    lines = art.render("hola", "slant").splitlines()
    assert len({len(line) for line in lines}) == 1


def test_render_rejects_unknown_font():
    with pytest.raises(art.FontNotFound):
        art.render("hola", "no-existe-esta-fuente")


def test_recommend_prefers_a_font_that_fits_narrow_terminals():
    font, why = art.recommend("cli", art.DEFAULT_FONTS, max_width=80, narrow=60)
    assert font in art.DEFAULT_FONTS
    assert art.width_of("cli", font) <= 60
    assert why


def test_recommend_gives_up_loudly_when_nothing_fits():
    font, why = art.recommend("un-wordmark-larguisimo", art.DEFAULT_FONTS, max_width=10, narrow=5)
    assert font is None
    assert "shorten" in why.lower()


def test_recommend_never_picks_a_font_that_does_not_draw_a_logo():
    """`term` mide 8 columnas para cualquier texto: sin filtrar gana siempre.

    Es la razón por la que la recomendación tiene que mirar la clasificación y no
    sólo el ancho: lo más angosto del catálogo es justamente lo que no dibuja.
    """
    # Sin `slant` en la lista: si la regla de preferencia tapara el filtro, este
    # test pasaría igual sin filtro y no guardaría nada.
    font, _ = art.recommend("logolith", ["term", "morse", "standard"])
    assert font == "standard"


def test_recommend_gives_up_when_nothing_in_the_list_draws_a_logo():
    font, why = art.recommend("logolith", ["term", "morse"])
    assert font is None
    assert "none of the 2 draws a usable logo" in why


def test_recommend_names_the_most_compact_alternative():
    """La regla prefiere slant; que lo diga no la vuelve menos opinada, la vuelve
    revisable: quien la lee ve qué está dejando pasar y cuánto cuesta."""
    font, why = art.recommend("logolith", ["slant", "short", "standard"])
    assert font == art.PREFERRED_FONT
    assert "short" in why
    assert str(art.width_of("logolith", "short")) in why


def test_recommend_from_agrees_with_recommend():
    perfiles = art.classify("logolith", ["slant", "smblock", "standard"])
    assert art.recommend_from(perfiles) == art.recommend(
        "logolith", ["slant", "smblock", "standard"]
    )


def test_render_does_not_wrap_a_wide_font_into_two_blocks():
    """pyfiglet envuelve a 80 columnas por defecto y parte el wordmark en silencio.

    `banner3-D` necesita 80 columnas para "logolith": con el envoltorio activo la
    `h` final quedaba en un segundo bloque debajo, y el ancho medido (69) pasaba
    por debajo del límite, así que la fuente parecía entrar.
    """
    alto_una_linea = len(art.render("l", "banner3-D").splitlines())
    assert len(art.render("logolith", "banner3-D").splitlines()) == alto_una_linea
    assert art.width_of("logolith", "banner3-D") == 80


def test_render_does_not_pad_right_to_left_fonts_to_the_wrap_width():
    """Con justificación automática, una fuente RTL se rellena hasta el ancho pedido.

    Al desactivar el envoltorio eso daba logos de 9999 columnas. Son cuatro fuentes
    y ninguna está entre las recomendadas, así que sin este test la regresión sólo
    aparecería recorriendo el catálogo entero.
    """
    for font in ("jerusalem", "ivrit", "mshebrew210", "mirror"):
        assert art.width_of("cli", font) < 100


# --- clasificación del catálogo -------------------------------------------------


def test_classify_orders_by_width_and_skips_broken_fonts():
    perfiles = art.classify("cli", ["smblock", "slant", "no-existe-esta-fuente"])
    assert [p.name for p in perfiles] == ["smblock", "slant"]
    assert perfiles[0].width <= perfiles[1].width


def test_classify_assigns_the_tier_that_matches_the_width():
    for perfil in art.classify("logolith"):
        assert perfil.tier == art.tier_of(perfil.width)
        assert (perfil.tier == "oversized") == (perfil.width > art.TIER_LIMITS["wide"])


def test_profile_reports_non_ascii_art():
    """El arte viaja como .txt a otro proyecto: si usa glifos raros hay que avisarlo."""
    assert art.profile("cli", "standard").ascii_only
    assert not art.profile("cli", "smblock").ascii_only


def test_profile_returns_none_instead_of_raising_for_a_broken_font():
    assert art.profile("cli", "no-existe-esta-fuente") is None


def test_usable_excludes_fonts_that_are_too_wide_or_too_tall():
    perfiles = art.classify("logolith")
    assert all(p.width <= 80 and p.height <= art.MAX_HEIGHT for p in perfiles if p.usable)
    assert any(not p.usable for p in perfiles)


def test_profile_flags_fonts_that_do_not_draw_anything():
    """`term` devuelve el texto sin tocar; `morse` lo codifica en una línea.

    Ninguna dibuja un logo, y como son las más angostas del catálogo encabezan el
    tramo compacta si no se las marca.
    """
    assert art.profile("logolith", "term").literal
    assert not art.profile("logolith", "term").is_banner
    assert not art.profile("logolith", "morse").is_banner
    assert art.profile("logolith", "slant").is_banner


def test_usable_requires_drawing_a_logo():
    assert all(p.is_banner for p in art.classify("logolith") if p.usable)


# --- coloreado ------------------------------------------------------------------


@pytest.mark.parametrize("mode", list(colorize.MODES))
def test_every_mode_colors_char_by_char(mode):
    """Un solo estilo para todo el bloque sería un logo monocromo: el bug clásico."""
    logo = art.render("abc", "standard")
    text = colorize.render(logo, ["#000080", "#4040c0", "#8080ff"], mode, seed=1)
    styles = {str(span.style) for span in text.spans}
    assert len(styles) > 1, f"el modo {mode} pintó todo del mismo color"


def test_noise_is_reproducible_with_the_same_seed():
    """Sin seed fija el logo cambiaría en cada arranque del CLI: eso es un bug."""
    logo = art.render("abc", "standard")
    colors = ["#004d00", "#008000", "#3cff3c"]
    a = colorize.render(logo, colors, "noise", seed=7)
    b = colorize.render(logo, colors, "noise", seed=7)
    c = colorize.render(logo, colors, "noise", seed=8)
    assert [str(s.style) for s in a.spans] == [str(s.style) for s in b.spans]
    assert [str(s.style) for s in a.spans] != [str(s.style) for s in c.spans]


def test_unknown_mode_names_the_valid_options():
    with pytest.raises(ValueError, match="horizontal"):
        colorize.render("x", ["#fff"], "inventado")


# --- el invariante: la muestra no miente ----------------------------------------


@pytest.mark.parametrize("mode", list(colorize.MODES))
def test_generated_module_renders_like_the_sheet(mode):
    """El módulo generado debe pintar EXACTAMENTE lo que mostró la matriz."""
    logo = art.render("demo", "smblock")
    colors = ["#3cff3c", "#008000", "#004d00"]

    module = scaffold.build_module(logo, package="demo_cli", colors=colors, mode=mode, seed=3)
    namespace: dict = {}
    exec(compile(module, "logo.py", "exec"), namespace)

    from_module = namespace["build_logo_text"](logo)
    from_sheet = colorize.render(logo, colors, mode, seed=3)

    assert from_module.plain == from_sheet.plain
    assert [str(s.style) for s in from_module.spans] == [str(s.style) for s in from_sheet.spans]


@pytest.mark.parametrize(
    "font",
    [
        "slant",  # la default del proyecto: el arte lleva barras invertidas
        "smblock",  # la del logo de logolith
        "3d-ascii",  # producía un fallback distinto del arte, en silencio
        "ascii12",  # el arte cortaba el literal y el módulo no compilaba
        "cosmic",  # una barra seguida de dígito se leía como escape octal
        "train",  # idem, con otro síntoma
    ],
)
def test_generated_fallback_is_byte_identical_to_the_art(font, recwarn):
    """El fallback tiene que ser el arte, no una versión que Python reinterpretó.

    Es la misma promesa que sostiene `test_generated_module_renders_like_the_sheet`
    pero en el otro camino del módulo: cuando falta `logo.txt`, lo que se imprime
    sale de acá. Ningún test leía `_FALLBACK`, y por eso 48 de las 571 fuentes
    generaban en silencio un logo distinto del elegido.
    """
    logo = art.render("demo", font)
    module = scaffold.build_module(logo, package="demo_cli", colors=["#3cff3c"])

    namespace: dict = {}
    exec(compile(module, "logo.py", "exec"), namespace)

    assert namespace["_FALLBACK"] == logo + "\n"
    assert not [w for w in recwarn.list if issubclass(w.category, SyntaxWarning)]


def test_scaffold_refuses_to_invent_a_palette():
    """logolith no trae colores propios: sin paleta no hay módulo."""
    with pytest.raises(ValueError):
        scaffold.build_module("x", package="p", colors=[])


def test_scaffold_readme_imports_the_generated_logo_package():
    readme = scaffold.build_readme("mi_cli")
    assert "from mi_cli.logo import render_logo" in readme
    assert "logo.txt" in readme


# --- paletas --------------------------------------------------------------------


def test_gradient_from_goes_dark_to_light():
    dark, mid, light = palettes_mod.gradient_from("#2563eb")
    luma = lambda h: sum(palettes_mod._hex_to_rgb(h))  # noqa: E731
    assert luma(dark) < luma(mid) < luma(light)


def test_gradient_from_rejects_garbage():
    with pytest.raises(PaletteError):
        palettes_mod.gradient_from("azul")


def test_wizard_derives_and_validates_the_requested_number_of_colors():
    assert len(wizard.ramp_from_stops(["#2563eb"])) == 3
    assert wizard.ramp_from_stops(["#000000", "#ffffff"]) == ["#000000", "#808080", "#ffffff"]
    assert wizard.ramp_from_stops(["#000000", "#808080", "#ffffff"]) == [
        "#000000",
        "#808080",
        "#ffffff",
    ]


def test_wizard_color_palette_offers_distinct_hex_choices():
    colors = [color for _, color in wizard.COLOR_SWATCHES]
    assert len(colors) == len(set(colors))
    assert all(color.startswith("#") and len(color) == 7 for color in colors)


def test_wizard_selection_reverses_the_ramp_by_default():
    selection = wizard.Selection(
        "demo", "smblock", ["#000000", "#808080", "#ffffff"], "zones", False, 0
    )
    assert selection.colors == ["#ffffff", "#808080", "#000000"]


def test_wizard_discovers_top_level_and_src_packages(tmp_path: Path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "__init__.py").touch()
    (tmp_path / "src" / "library").mkdir(parents=True)
    (tmp_path / "src" / "library" / "__init__.py").touch()
    (tmp_path / "app" / "nested").mkdir()
    (tmp_path / "app" / "nested" / "__init__.py").touch()

    targets = wizard.discover_packages(tmp_path)
    assert targets == [
        wizard.PackageTarget("app", tmp_path / "app"),
        wizard.PackageTarget("library", tmp_path / "src" / "library"),
    ]


def test_wizard_rejects_a_target_outside_the_current_repository(tmp_path: Path):
    assert wizard._target_from_path(tmp_path, "escape", "../escape") is None


def test_wizard_rejects_an_export_path_outside_the_current_repository(tmp_path: Path):
    package = tmp_path / "app"
    assert wizard._path_inside_repository(tmp_path, package, "../../escape/logo.py") is None


def test_blend_needs_two_colors():
    with pytest.raises(PaletteError, match="hexA"):
        palettes_mod.from_blends(["#cc0000"])


def test_blend_midpoint_sits_between_both_colors():
    (palette,) = palettes_mod.from_blends(["#000000:#ffffff"])
    assert palette.ramp[1] == "#808080"


def test_palettes_file_requires_three_stops(tmp_path: Path):
    bad = tmp_path / "p.json"
    bad.write_text(json.dumps({"azul": {"ramp": ["#000080", "#5c8cff"]}}), encoding="utf-8")
    with pytest.raises(PaletteError, match="3 colors"):
        palettes_mod.from_file(bad)


def test_palettes_file_reports_bad_json_cleanly(tmp_path: Path):
    bad = tmp_path / "p.json"
    bad.write_text("{no es json", encoding="utf-8")
    with pytest.raises(PaletteError, match="Invalid JSON"):
        palettes_mod.from_file(bad)


def test_collect_ignores_agent_directories(tmp_path: Path):
    """Las skills instaladas traen colores de ejemplo que no son del proyecto."""
    (tmp_path / "app.py").write_text('console.print("[green]ok[/green]")', encoding="utf-8")
    agent_dir = tmp_path / ".claude" / "skills"
    agent_dir.mkdir(parents=True)
    (agent_dir / "otro.py").write_text("#ff1493\n" * 50, encoding="utf-8")

    counter = palettes_mod.collect(tmp_path)
    assert "#ff1493" not in counter
    assert counter["#008000"] == 1, "la etiqueta de cierre no es un uso más del color"


def test_gather_keeps_the_explicit_choice_over_the_heuristic():
    palettes = palettes_mod.gather(colors=["#2563eb"], blends=["#2563eb:#000000"])
    assert [p.name for p in palettes] == ["#2563eb→#000000", "#2563eb"]


# --- hoja de contactos ----------------------------------------------------------


def _palettes():
    return [
        Palette("uno", ["#004d00", "#008000", "#3cff3c"], "nota"),
        Palette("dos", ["#000080", "#0000cc", "#5c8cff"], ""),
    ]


def test_build_numbers_every_cell_of_the_matrix():
    variants = sheet.build(["slant", "smblock"], _palettes(), ["zones", "noise"])
    assert len(variants) == 2 * 2 * 2
    assert [v.n for v in variants] == list(range(1, 9))


def test_seed_is_recorded_only_where_it_matters():
    variants = sheet.build(["slant"], _palettes()[:1], ["zones", "noise"], seed=5)
    by_mode = {v.mode: v.seed for v in variants}
    assert by_mode == {"zones": None, "noise": 5}


def test_default_gradient_runs_light_to_dark():
    (variant,) = sheet.build(["slant"], _palettes()[:1], ["zones"])
    assert variant.gradient_left_to_right == ["#3cff3c", "#008000", "#004d00"]
    (inverted,) = sheet.build(["slant"], _palettes()[:1], ["zones"], dark_to_light=True)
    assert inverted.gradient_left_to_right == ["#004d00", "#008000", "#3cff3c"]


def test_build_refuses_to_guess_a_palette():
    with pytest.raises(SheetError, match="Palettes"):
        sheet.build(["slant"], [], ["zones"])


def test_resolve_modes_expands_all():
    assert sheet.resolve_modes(["all"]) == list(colorize.MODES)
    assert sheet.resolve_modes([]) == [colorize.DEFAULT_MODE]


def test_manifest_round_trips(tmp_path: Path):
    """El agente no ve el color: lo único que lo conecta con la elección es esto."""
    original = sheet.build(["slant"], _palettes(), ["zones", "horizontal"], seed=2)
    path = tmp_path / "m.json"
    sheet.write_manifest(path, "mi-cli", original, dark_to_light=True)

    wordmark, restored = sheet.read_manifest(path)
    assert wordmark == "mi-cli"
    assert restored == original


def test_pick_says_the_valid_range():
    variants = sheet.build(["slant"], _palettes()[:1], ["zones"])
    assert sheet.pick(variants, 1).n == 1
    with pytest.raises(SheetError, match="there are 1"):
        sheet.pick(variants, 99)


def test_read_manifest_rejects_a_foreign_json(tmp_path: Path):
    path = tmp_path / "m.json"
    path.write_text(json.dumps({"otra": "cosa"}), encoding="utf-8")
    with pytest.raises(SheetError, match="manifest"):
        sheet.read_manifest(path)


# --- CLI ------------------------------------------------------------------------


def test_sheet_without_palettes_explains_the_four_ways():
    result = runner.invoke(app, ["sheet", "mi-cli"])
    assert result.exit_code == 1
    assert "--project" in result.output and "--blend" in result.output


def test_sheet_prints_the_matrix_and_writes_the_manifest(tmp_path: Path):
    manifest = tmp_path / "m.json"
    result = runner.invoke(
        app,
        [
            "sheet",
            "cli",
            "--color",
            "#2563eb",
            "--font",
            "smblock",
            "--mode",
            "all",
            "--manifest",
            str(manifest),
        ],
    )
    assert result.exit_code == 0
    # La consola de pruebas envuelve líneas: se compara sin depender del ancho.
    assert "(1)" in result.output.replace(" ", "")
    assert "5 variants" in " ".join(result.output.split())
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert len(data["variants"]) == 5


def test_sheet_warns_when_the_output_is_not_a_terminal():
    """Elegir color en un pipe es elegir a ciegas; hay que decirlo."""
    result = runner.invoke(app, ["sheet", "cli", "--color", "#2563eb", "--font", "slant"])
    assert "not a real terminal" in result.output


def test_gen_writes_the_versioned_txt(tmp_path: Path):
    out = tmp_path / "resources" / "logo.txt"
    result = runner.invoke(app, ["gen", "cli", "--font", "smblock", "-o", str(out)])
    assert result.exit_code == 0
    assert out.read_text(encoding="utf-8") == art.render("cli", "smblock") + "\n"


def test_eject_resolves_the_chosen_number_against_the_manifest(tmp_path: Path):
    manifest = tmp_path / "m.json"
    runner.invoke(
        app,
        [
            "sheet",
            "cli",
            "--color",
            "#2563eb",
            "--font",
            "smblock",
            "--mode",
            "horizontal",
            "--manifest",
            str(manifest),
        ],
    )
    module_path = tmp_path / "logo" / "__init__.py"
    readme_path = tmp_path / "logo" / "README.md"
    result = runner.invoke(
        app,
        [
            "eject",
            "--package",
            "mi_cli",
            "--manifest",
            str(manifest),
            "--pick",
            "1",
            "-o",
            str(module_path),
            "--readme-out",
            str(readme_path),
        ],
    )
    assert result.exit_code == 0

    source = module_path.read_text(encoding="utf-8")
    chosen = sheet.pick(sheet.read_manifest(manifest)[1], 1)
    assert repr(chosen.gradient_left_to_right) in source
    assert 'in "horizontal" mode' in source
    assert "from mi_cli.logo import render_logo" in readme_path.read_text(encoding="utf-8")


def test_eject_needs_a_pick_when_given_a_manifest(tmp_path: Path):
    manifest = tmp_path / "m.json"
    runner.invoke(
        app, ["sheet", "cli", "--color", "#2563eb", "--font", "slant", "--manifest", str(manifest)]
    )
    result = runner.invoke(app, ["eject", "--package", "p", "--manifest", str(manifest)])
    assert result.exit_code == 1
    assert "--pick" in result.output


def test_eject_without_a_manifest_still_needs_colors():
    result = runner.invoke(app, ["eject", "cli", "--package", "p"])
    assert result.exit_code == 1
    assert "--colors" in result.output


def test_modes_lists_every_mode():
    result = runner.invoke(app, ["modes"])
    assert result.exit_code == 0
    for name in colorize.MODES:
        assert name in result.output


def test_fonts_measures_and_recommends():
    result = runner.invoke(app, ["fonts", "cli"])
    assert result.exit_code == 0
    assert "Recommendation" in result.output


def test_palette_on_a_project_without_colors(tmp_path: Path):
    (tmp_path / "vacio.py").write_text("x = 1\n", encoding="utf-8")
    result = runner.invoke(app, ["palette", str(tmp_path)])
    assert result.exit_code == 0
    assert "No colors detected" in result.output


def test_no_subcommand_shows_help_when_there_is_no_terminal():
    result = runner.invoke(app, [])
    assert result.exit_code == 0
    assert "Usage:" in result.output
    assert "sheet" in result.output


@pytest.mark.parametrize("script", ["install.sh", "uninstall.sh", "scripts/detect-installs.sh"])
def test_shell_scripts_have_valid_syntax(script: str):
    path = Path(__file__).parents[1] / script
    result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def _fake_venv(path: Path) -> Path:
    """Un entorno de mentira que el detector reconoce por su ejecutable."""
    binary = path / "bin" / "logolith"
    binary.parent.mkdir(parents=True)
    binary.write_text('#!/bin/sh\necho "logolith v9.9.9"\n', encoding="utf-8")
    binary.chmod(0o755)
    return path


def test_uninstaller_refuses_to_delete_without_consent(tmp_path: Path):
    """Sin terminal y sin --yes no puede borrar: el entorno tiene que sobrevivir."""
    root = Path(__file__).parents[1]
    venv = _fake_venv(tmp_path / "venv")
    result = subprocess.run(
        [str(root / "uninstall.sh"), "--venv-path", str(venv)],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        cwd=root,
        env={"HOME": str(tmp_path / "home"), "PATH": "/usr/bin:/bin"},
    )
    assert result.returncode != 0
    assert "Sin terminal interactiva" in result.stderr
    assert (venv / "bin" / "logolith").exists(), "borró sin que nadie confirmara"


def test_uninstaller_removes_the_environment_when_told_to(tmp_path: Path):
    root = Path(__file__).parents[1]
    venv = _fake_venv(tmp_path / "venv")
    result = subprocess.run(
        [str(root / "uninstall.sh"), "--venv-path", str(venv), "--yes"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        cwd=root,
        env={"HOME": str(tmp_path / "home"), "PATH": "/usr/bin:/bin"},
    )
    assert result.returncode == 0, result.stderr
    assert not venv.exists()


def test_uninstaller_only_flag_leaves_the_other_kinds_alone(tmp_path: Path):
    """`--only` acota: pasar --venv-path no basta, el borrado es de todo."""
    root = Path(__file__).parents[1]
    venv = _fake_venv(tmp_path / "venv")
    result = subprocess.run(
        [
            str(root / "uninstall.sh"),
            "--venv-path",
            str(venv),
            "--only",
            "pipx",
            "--yes",
        ],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        cwd=root,
        env={"HOME": str(tmp_path / "home"), "PATH": "/usr/bin:/bin"},
    )
    assert result.returncode == 0, result.stderr
    assert (venv / "bin" / "logolith").exists(), "--only pipx borró el entorno"


def test_uninstaller_rejects_an_unknown_only_value(tmp_path: Path):
    root = Path(__file__).parents[1]
    result = subprocess.run(
        [str(root / "uninstall.sh"), "--only", "inventado"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        cwd=root,
        env={"HOME": str(tmp_path / "home"), "PATH": "/usr/bin:/bin"},
    )
    assert result.returncode != 0
    assert "Tipo desconocido" in result.stderr


def test_uninstaller_exits_clean_when_there_is_nothing(tmp_path: Path):
    root = Path(__file__).parents[1]
    result = subprocess.run(
        [str(root / "uninstall.sh"), "--venv-path", str(tmp_path / "no-existe")],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        cwd=root,
        env={"HOME": str(tmp_path / "home"), "PATH": "/usr/bin:/bin"},
    )
    assert result.returncode == 0, result.stderr
    assert "No hay nada que desinstalar" in result.stdout


def test_detector_reports_nothing_when_there_is_nothing(tmp_path: Path):
    """Con un HOME vacío y sin venv, el informe no inventa instalaciones."""
    root = Path(__file__).parents[1]
    result = subprocess.run(
        [
            "bash",
            "-c",
            f'source "{root}/scripts/detect-installs.sh"; '
            f'detect_installations "{tmp_path}/sin-venv"',
        ],
        capture_output=True,
        text=True,
        env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin"},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == ""


@pytest.mark.parametrize("variable", [None, "UV_TOOL_DIR", "XDG_DATA_HOME"])
def test_detector_finds_a_uv_tool_install(tmp_path: Path, variable: str | None):
    root = Path(__file__).parents[1]
    env = {"HOME": str(tmp_path / "home"), "PATH": "/usr/bin:/bin"}
    tools = tmp_path / "home/.local/share/uv/tools"
    if variable == "UV_TOOL_DIR":
        tools = tmp_path / "custom"
        env[variable] = str(tools)
    elif variable == "XDG_DATA_HOME":
        tools = tmp_path / "data/uv/tools"
        env[variable] = str(tmp_path / "data")
    venv = _fake_venv(tools / "logolith")
    result = subprocess.run(
        [str(root / "install.sh"), "--check", "--venv-path", str(tmp_path / "missing")],
        capture_output=True,
        text=True,
        cwd=root,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    assert "uv tool (comando global)" in result.stdout
    assert "9.9.9" in result.stdout
    assert str(venv) in result.stdout


@pytest.mark.parametrize("uv_available", [True, False])
def test_uninstaller_handles_a_uv_tool_install(tmp_path: Path, uv_available: bool):
    root = Path(__file__).parents[1]
    tools = tmp_path / "tools"
    venv = _fake_venv(tools / "logolith")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    if uv_available:
        fake_uv = bin_dir / "uv"
        fake_uv.write_text(
            '#!/bin/sh\n[ "$*" = "tool uninstall logolith" ] && rm -r "$UV_TOOL_DIR/logolith"\n',
            encoding="utf-8",
        )
        fake_uv.chmod(0o755)
    result = subprocess.run(
        [str(root / "uninstall.sh"), "--only", "uv-tool", "--yes"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        cwd=root,
        env={
            "HOME": str(tmp_path / "home"),
            "PATH": f"{bin_dir}:/usr/bin:/bin",
            "UV_TOOL_DIR": str(tools),
        },
    )
    assert result.returncode == 0, result.stderr
    assert venv.exists() is not uv_available
    if not uv_available:
        assert "uv tool uninstall logolith" in result.stdout


def test_resource_variant_generator_writes_the_manifest(tmp_path: Path):
    manifest = tmp_path / "variantes.json"
    script = Path(__file__).parents[1] / "resources" / "show_variants.py"
    result = subprocess.run(
        [
            sys.executable,
            str(script),
            "cli",
            "--color",
            "#2563eb",
            "--font",
            "smblock",
            "--no-color",
            "--manifest",
            str(manifest),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert len(json.loads(manifest.read_text(encoding="utf-8"))["variants"]) == 1
