"""Generación asistida para personas que ejecutan ``logolith`` sin argumentos.

Los subcomandos siguen siendo el contrato estable para agentes y automatización.
Este módulo sólo reúne sus decisiones en una conversación y confirma toda
escritura antes de exportar los dos archivos que necesita el CLI destino.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console
from rich.text import Text

from . import art, colorize, i18n, palettes, provenance, scaffold, settings, sheet, skillinstall
from .i18n import t

console = Console(highlight=False, soft_wrap=True)

# Es una carta de referencia para explorar, no una paleta de branding de
# logolith. Cada elección sigue quedando explícita en el módulo exportado.
# The names are in the message catalog, as `color.<name>`.
COLOR_SWATCHES = (
    ("red", "#dc2626"),
    ("orange", "#ea580c"),
    ("amber", "#d97706"),
    ("yellow", "#ca8a04"),
    ("green", "#16a34a"),
    ("teal", "#0f766e"),
    ("cyan", "#0891b2"),
    ("blue", "#2563eb"),
    ("indigo", "#4f46e5"),
    ("violet", "#7c3aed"),
    ("pink", "#db2777"),
    ("gray", "#64748b"),
)
_MANUAL_TARGET = "__manual_target__"

#: Returned by a step when the person picks "← Volver": the wizard goes back one
#: step, keeping what was chosen so far. Ctrl-C (None) still ends the wizard.
BACK = object()


@dataclass(frozen=True)
class Selection:
    wordmark: str
    font: str
    ramp: list[str]
    mode: str
    dark_to_light: bool
    seed: int

    @property
    def colors(self) -> list[str]:
        return list(self.ramp) if self.dark_to_light else list(reversed(self.ramp))


@dataclass(frozen=True)
class PackageTarget:
    """Paquete importable y directorio físico donde se escribirá el resultado."""

    package: str
    path: Path


def discover_packages(root: Path) -> list[PackageTarget]:
    """Encuentra paquetes Python de primer nivel en ``root`` y ``root/src``."""
    found: list[PackageTarget] = []
    for base in (root, root / "src"):
        if not base.is_dir():
            continue
        for candidate in sorted(base.iterdir()):
            if candidate.is_dir() and (candidate / "__init__.py").is_file():
                target = PackageTarget(candidate.name, candidate)
                if target not in found:
                    found.append(target)
    return found


def repository_root(cwd: Path) -> Path:
    """Raíz Git del directorio actual, o el directorio actual si no hay Git."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return cwd.resolve()
    return Path(result.stdout.strip()).resolve() if result.returncode == 0 else cwd.resolve()


def ramp_from_stops(stops: list[str]) -> list[str]:
    """Convierte una, dos o tres decisiones humanas en una rampa reproducible."""
    if len(stops) == 1:
        return palettes.gradient_from(stops[0])
    if len(stops) == 2:
        return palettes.from_blends([f"{stops[0]}:{stops[1]}"])[0].ramp
    if len(stops) == 3:
        # `gradient_from` valida el hex sin modificar la rampa explícita.
        for color in stops:
            palettes.gradient_from(color)
        return list(stops)
    raise ValueError(t("wizard.one_to_three_colors"))


def _style(questionary):
    return questionary.Style(
        [
            ("qmark", "fg:#0891b2 bold"),
            ("question", "fg:white bold"),
            ("pointer", "fg:#0891b2 bold"),
            ("highlighted", "fg:#67e8f9 bold"),
            ("selected", "fg:#67e8f9 bold"),
            ("instruction", "fg:#64748b"),
        ]
    )


def _text(questionary, message: str, *, default: str = "", **extra) -> str | None:
    value = questionary.text(
        message, default=default, style=_style(questionary), qmark="", **extra
    ).ask()
    value = (value or "").strip()
    return value or None


def _confirm(questionary, message: str) -> bool:
    return bool(
        questionary.confirm(
            message,
            default=False,
            instruction=t("wizard.confirm_hint"),
            style=_style(questionary),
            qmark="",
        ).ask()
    )


def _bind_key(question, key: str, answer) -> None:
    """Make a key close the menu with an answer, as if that choice had been picked."""

    @question.application.key_bindings.add(key, eager=True)
    def _(event):
        # questionary only collapses the menu on Enter; erase it so it does not pile up.
        event.app.erase_when_done = True
        event.app.exit(result=answer)


def _select(questionary, message: str, choices, default=None, *, keys=None, hint: str = " "):
    """Ask with a menu. `keys` maps extra key names to the answer each one gives."""
    values = [c.value for c in choices if isinstance(c, questionary.Choice)]
    extra = {"default": default} if default is not None and default in values else {}
    question = questionary.select(
        message,
        choices=choices,
        style=_style(questionary),
        qmark="",
        instruction=hint,
        **extra,
    )
    for key, answer in (keys or {}).items():
        _bind_key(question, key, answer)
    return question.ask()


def _with_back(questionary, choices: list, label: str | None = None) -> list:
    """The step's choices plus a separator and the back option, always last."""
    return [
        *choices,
        questionary.Separator(),
        questionary.Choice(label or t("wizard.back"), value=BACK),
    ]


# Navigation sentinels: unique objects, so they can never collide with a font name.
_NEXT_PAGE = object()
_PREVIOUS_PAGE = object()
_FIRST_PAGE = object()
_FILTER_TIER = object()
_TOGGLE_ASCII = object()
_ALL_TIERS = object()


def _ascii_choice(questionary, ascii_only: bool):
    state = t("cli.yes" if ascii_only else "cli.no")
    return questionary.Choice(t("wizard.ascii_only", state=state), value=_TOGGLE_ASCII)


def _font_menu(questionary, current: art.Page, ascii_only: bool) -> list:
    choices = [
        questionary.Choice(
            f"{position:>3} {'★' if profile.name in art.RECOMMENDED_FONTS else ' '} "
            f"{profile.name:14} {profile.width}×{profile.height}",
            value=profile.name,
        )
        for position, profile in enumerate(current.items, start=current.start)
    ]
    choices.append(questionary.Separator())
    if current.number < current.pages:
        choices.append(questionary.Choice(t("wizard.next_page"), value=_NEXT_PAGE))
    if current.number > 1:
        choices.append(questionary.Choice(t("wizard.previous_page"), value=_PREVIOUS_PAGE))
    choices.append(questionary.Choice(t("wizard.filter_tier"), value=_FILTER_TIER))
    choices.append(_ascii_choice(questionary, ascii_only))
    if current.number > 1:
        choices.append(questionary.Choice(t("wizard.first_page"), value=_FIRST_PAGE))
    choices.append(questionary.Choice(t("wizard.back_to_text"), value=BACK))
    return choices


def _ask_filters(questionary, profiles, ascii_only: bool):
    """Filter menu: tier with its count, plus the ASCII toggle.

    Returns (tier, ascii_only), BACK to keep the previous filters, or None to cancel.
    """
    while True:
        choices = [
            questionary.Choice(
                t("wizard.all_tiers", count=len(art.browse(profiles, ascii_only=ascii_only))),
                value=_ALL_TIERS,
            )
        ]
        for tier in art.TIERS:
            count = len(art.browse(profiles, tier=tier, ascii_only=ascii_only))
            label = f"{t(f'tier.{tier}')} ({count}) · {t(f'tier.{tier}.description')}"
            choices.append(questionary.Choice(label, value=tier))
        choices.append(questionary.Separator())
        choices.append(_ascii_choice(questionary, ascii_only))
        choices.append(questionary.Choice(t("wizard.back_to_fonts"), value=BACK))
        answer = _select(questionary, t("wizard.filter_title"), choices)
        if answer is None or answer is BACK:
            return answer
        if answer is _TOGGLE_ASCII:
            ascii_only = not ascii_only
            continue
        return (None if answer is _ALL_TIERS else answer), ascii_only


def _choose_font(questionary, wordmark: str, profiles=None, current_font: str | None = None):
    """Browse the measured catalogue page by page and return the chosen font.

    The catalogue is measured once per wordmark: filters and pages only re-slice
    the profiles already in hand, and the caller can pass them back in after a
    "← Volver". Returns the font name, BACK, or None when the person cancels.
    """
    if profiles is None:
        with console.status(t("wizard.measuring")):
            profiles = art.classify(wordmark)
    tier: str | None = None
    ascii_only = False
    last_good = (tier, ascii_only)
    # The page is tracked by its first font, not by its number: page sizes follow
    # the terminal width, so a resize between pages must not skip or repeat fonts.
    anchor = 0
    if current_font is not None:
        names = [p.name for p in art.browse(profiles)]
        if current_font in names:
            anchor = names.index(current_font)
    while True:
        browsed = art.browse(profiles, tier=tier, ascii_only=ascii_only)
        if not browsed:
            console.print(f"[yellow]{t('wizard.no_fonts')}[/yellow]")
            filters = _ask_filters(questionary, profiles, ascii_only)
            if filters is None:
                return None
            tier, ascii_only = last_good if filters is BACK else filters
            anchor = 0
            continue
        last_good = (tier, ascii_only)
        current = sheet.grid_page(browsed, console.width, anchor=anchor)
        anchor = current.start - 1
        console.print()
        sheet.print_font_page(console, wordmark, current)
        keys = {}
        if current.number > 1:
            keys["left"] = _PREVIOUS_PAGE
        if current.number < current.pages:
            keys["right"] = _NEXT_PAGE
        answer = _select(
            questionary,
            t("wizard.choose_font"),
            _font_menu(questionary, current, ascii_only),
            default=current_font,
            keys=keys,
            hint=t("wizard.page_keys") if keys else " ",
        )
        if answer is None or answer is BACK:
            return answer
        if answer is _NEXT_PAGE:
            anchor = current.start - 1 + len(current.items)
        elif answer is _PREVIOUS_PAGE:
            anchor = sheet.previous_grid_start(browsed, console.width, current.start - 1)
        elif answer is _FIRST_PAGE:
            anchor = 0
        elif answer is _TOGGLE_ASCII:
            ascii_only, anchor = not ascii_only, 0
        elif answer is _FILTER_TIER:
            filters = _ask_filters(questionary, profiles, ascii_only)
            if filters is None:
                return None
            if filters is not BACK:
                (tier, ascii_only), anchor = filters, 0
        else:
            return answer


def _show_color_palette() -> None:
    """Imprime muestras reales antes de pedir cada parada del gradiente."""
    console.print(f"[dim]{t('wizard.reference_palette')}[/dim]")
    swatches = Text()
    for index, (name, color) in enumerate(COLOR_SWATCHES, start=1):
        swatches.append("  ███ ", style=color)
        swatches.append(f"{t(f'color.{name}'):<10}", style="dim")
        if index % 3 == 0:
            swatches.append("\n")
    console.print(swatches)


def _ask_color(questionary, label: str, previous: str | None = None):
    """One gradient stop: a swatch, a custom hex, BACK, or None to cancel."""
    while True:
        _show_color_palette()
        choices = [
            questionary.Choice(f"{t(f'color.{name}'):10} {color}", value=color)
            for name, color in COLOR_SWATCHES
        ]
        choices.extend(
            [
                questionary.Separator(),
                questionary.Choice(t("wizard.other_color"), value="__custom__"),
                questionary.Choice(t("wizard.back"), value=BACK),
            ]
        )
        selected = _select(questionary, label, choices, default=previous)
        if selected != "__custom__":
            return selected
        # An empty custom color goes back to the swatches instead of ending the wizard.
        custom = _text(questionary, t("wizard.custom_color"), default=previous or "")
        if custom is not None:
            return custom


#: Message of each stop, by how many colors were asked for: `wizard.stop_<name>`.
STOP_NAMES = {1: ["base"], 2: ["first", "second"], 3: ["dark", "medium", "light"]}


def _ask_stops(questionary, previous: list[str] | None = None):
    """The gradient stops the person picked, BACK, or None to cancel.

    "← Volver" on a color goes to the previous color, and on the first one back
    to how many colors. An invalid color is reported and asked again, instead
    of ending the wizard.
    """
    # What was picked for each count, so going back and forth keeps it.
    drafts: dict[int, list[str]] = {len(previous): list(previous)} if previous else {}
    remembered = len(previous) if previous else None
    while True:
        count = _select(
            questionary,
            t("wizard.how_many_colors"),
            _with_back(
                questionary,
                [
                    questionary.Choice(t("wizard.one_color"), value=1),
                    questionary.Choice(t("wizard.two_colors"), value=2),
                    questionary.Choice(t("wizard.three_colors"), value=3),
                ],
                t("wizard.back_to_font"),
            ),
            default=remembered,
        )
        if count is None or count is BACK:
            return count
        remembered = count
        labels = [t(f"wizard.stop_{name}") for name in STOP_NAMES[count]]
        stops = list(drafts.get(count, []))
        index = 0
        while 0 <= index < count:
            known = stops[index] if index < len(stops) else None
            color = _ask_color(questionary, labels[index], previous=known)
            if color is None:
                return None
            if color is BACK:
                index -= 1
                continue
            stops = [*stops[:index], color, *stops[index + 1 :]]
            index += 1
        drafts[count] = stops
        if index < 0:
            continue
        try:
            ramp_from_stops(stops)
        except (palettes.PaletteError, ValueError) as exc:
            console.print(t("wizard.invalid_color", error=exc))
            continue
        return stops


def _show_ramp_preview(logo: str, ramp: list[str]) -> None:
    console.print()
    console.rule(t("wizard.ramp_preview"), style="dim")
    console.print(
        colorize.render(logo, list(reversed(ramp)), colorize.DEFAULT_MODE),
        highlight=False,
        soft_wrap=False,
    )


def _show_mode_previews(logo: str, colors: list[str]) -> None:
    console.print()
    console.rule(t("wizard.mode_preview"), style="dim")
    for mode, description in colorize.describe():
        console.print(f"[bold]{mode}[/bold] [dim]· {description}[/dim]")
        console.print(colorize.render(logo, colors, mode, seed=0), highlight=False, soft_wrap=False)
        console.print()


def _show_orientation_previews(logo: str, ramp: list[str], mode: str, seed: int = 0) -> None:
    console.print()
    console.rule(t("wizard.direction_preview"), style="dim")
    for label, colors in (
        (t("wizard.light_to_dark"), list(reversed(ramp))),
        (t("wizard.dark_to_light"), list(ramp)),
    ):
        console.print(f"[bold]{label}[/bold]")
        console.print(
            colorize.render(logo, colors, mode, seed=seed), highlight=False, soft_wrap=False
        )
        console.print()


def _safe_package_name(wordmark: str) -> str:
    candidate = re.sub(r"\W+", "_", wordmark.lower()).strip("_")
    return candidate or "mi_cli"


def _target_from_path(root: Path, package: str, relative_path: str) -> PackageTarget | None:
    """Resuelve un destino sin permitir que el asistente salga del repositorio."""
    target_path = (root / relative_path).resolve()
    try:
        target_path.relative_to(root.resolve())
    except ValueError:
        console.print(f"[red]{t('wizard.target_outside')}[/red]")
        return None
    return PackageTarget(package, target_path)


def _path_inside_repository(root: Path, base: Path, relative_path: str) -> Path | None:
    """Ruta de exportación dentro de la raíz; rechaza absolutos y ``..``."""
    path = (base / relative_path).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        console.print(f"[red]{t('wizard.output_outside')}[/red]")
        return None
    return path


def _ask_target(questionary, root: Path, wordmark: str) -> PackageTarget | None:
    """Propone paquetes del repo actual y conserva una salida manual controlada."""
    console.print(f"[dim]{t('wizard.target_repository', root=root)}[/dim]")
    targets = discover_packages(root)
    choices = [
        questionary.Choice(f"{target.package}  ·  {target.path.relative_to(root)}", value=target)
        for target in targets
    ]
    choices.append(questionary.Choice(t("wizard.manual_target"), value=_MANUAL_TARGET))
    selected = _select(questionary, t("wizard.which_package"), _with_back(questionary, choices))
    if selected is None or selected is BACK:
        return selected
    if selected != _MANUAL_TARGET:
        return selected

    package = _text(questionary, t("wizard.package_name"), default=_safe_package_name(wordmark))
    if package is None:
        return BACK
    relative_path = _text(
        questionary, t("wizard.package_directory"), default=package.replace(".", "/")
    )
    if relative_path is None:
        return BACK
    return _target_from_path(root, package, relative_path)


def _show_preview(selection: Selection) -> str:
    logo = art.render(selection.wordmark, selection.font)
    console.print()
    console.rule(t("wizard.preview"), style="dim")
    console.print(
        colorize.render(logo, selection.colors, selection.mode, seed=selection.seed),
        highlight=False,
        soft_wrap=False,
    )
    direction = t("sheet.dark_to_light" if selection.dark_to_light else "sheet.light_to_dark")
    summary = t("wizard.summary", font=selection.font, mode=selection.mode, direction=direction)
    console.print(f"[dim]{summary}[/dim]")
    return logo


def _export(questionary, selection: Selection, logo: str):
    """Write the package after confirmation. Returns BACK to return to the last step."""
    root = repository_root(Path.cwd())
    target = _ask_target(questionary, root, selection.wordmark)
    if target is None or target is BACK:
        return target
    resource_rel = "logo/logo.txt"
    logo_dir = target.path / "logo"
    resource_path = logo_dir / "logo.txt"
    module_path = logo_dir / "__init__.py"
    readme_path = logo_dir / "README.md"
    question = t(
        "wizard.confirm_export",
        resource=resource_path.relative_to(root),
        module=module_path.relative_to(root),
        guide=readme_path.relative_to(root),
    )
    if not _confirm(questionary, question):
        # Declining the write is not quitting: go back to the last step.
        return BACK

    module = scaffold.build_module(
        logo,
        package=target.package,
        colors=selection.colors,
        resource_rel=resource_rel,
        mode=selection.mode,
        seed=selection.seed,
    )
    command = provenance.eject_command(
        selection.wordmark,
        package=target.package,
        font=selection.font,
        mode=selection.mode,
        seed=selection.seed,
        colors=selection.colors,
        output=module_path,
        resource_out=resource_path,
        readme_out=readme_path,
    )
    module = provenance.stamp(module, command, comment="#")
    guide = provenance.stamp_guide(scaffold.build_readme(target.package), module_path, comment="#")
    resource_path.parent.mkdir(parents=True, exist_ok=True)
    module_path.parent.mkdir(parents=True, exist_ok=True)
    resource_path.write_text(logo + "\n", encoding="utf-8")
    module_path.write_text(module, encoding="utf-8")
    readme_path.write_text(guide, encoding="utf-8")
    for key, path in (
        ("cli.art_written", resource_path),
        ("cli.module_written", module_path),
        ("cli.guide_written", readme_path),
    ):
        console.print(f"[green]✓[/green] {t(key, path=path.relative_to(root))}")
    return True


def _ask_seed(questionary, previous: int):
    """The seed of the noise mode: keep it, type another one, or go back."""
    while True:
        answer = _select(
            questionary,
            t("wizard.seed_title"),
            _with_back(
                questionary,
                [
                    questionary.Choice(t("wizard.seed_keep", seed=previous), value="keep"),
                    questionary.Choice(t("wizard.seed_other"), value="other"),
                ],
            ),
        )
        if answer is None or answer is BACK:
            return answer
        if answer == "keep":
            return previous
        raw = _text(questionary, t("wizard.seed_input"), default=str(previous))
        if raw is None:
            continue
        try:
            return int(raw)
        except ValueError:
            console.print(f"[red]{t('wizard.seed_invalid')}[/red]")


def _show_title() -> None:
    console.print(f"[bold]logolith[/bold] [dim]{t('wizard.title')}[/dim]\n")


def _choose_language(questionary) -> None:
    """Pick the interface language from a list, apply it and save it."""
    current = i18n.current_language()
    choices = [questionary.Choice(name, value=code) for code, name in i18n.LANGUAGES.items()]
    answer = _select(
        questionary, t("wizard.language"), _with_back(questionary, choices), default=current
    )
    if answer is None or answer is BACK or answer == current:
        return
    i18n.set_language(answer)
    try:
        settings.save_language(answer)
    except (OSError, UnicodeDecodeError) as exc:
        # Still applied to this run.
        console.print(f"[yellow]{t('language.not_saved', error=exc)}[/yellow]")
    console.print()
    _show_title()


def _skill_choices(questionary, states: dict[str, str]) -> list:
    choices = []
    for scope, state in states.items():
        name = t(f"skill.scope_{scope}")
        choices.append(questionary.Separator(f"{name} · {t(f'skill.state_{state}')}"))
        verb = {"absent": "install", "outdated": "update", "modified": "replace"}.get(state)
        if verb:
            label = t(f"skill.menu_{verb}", scope=name)
            choices.append(questionary.Choice(label, value=(verb, scope)))
        if state != "absent":
            label = t("skill.menu_remove", scope=name)
            choices.append(questionary.Choice(label, value=("remove", scope)))
    return choices


def _manage_skill(questionary) -> None:
    """Install, update or remove the skill, for Claude Code. `logolith skill` covers the rest."""
    project = repository_root(Path.cwd())
    while True:
        try:
            states = {
                scope: skillinstall.skill_state(scope, project) for scope in skillinstall.SCOPES
            }
        except skillinstall.SkillError as exc:
            console.print(f"[red]{exc}[/red]")
            return
        answer = _select(
            questionary,
            t("skill.menu_title", project=project),
            _with_back(questionary, _skill_choices(questionary, states)),
        )
        if answer is None or answer is BACK:
            return
        verb, scope = answer
        edited = states[scope] == "modified"
        if edited and not _confirm(questionary, t(f"skill.confirm_{verb}")):
            continue
        change = skillinstall.remove if verb == "remove" else skillinstall.install
        try:
            result = change(scope, project, force=edited)
        except skillinstall.SkillError as exc:
            console.print(f"[red]{exc}[/red]")
            continue
        console.print(f"[green]✓[/green] {t(f'skill.{result.action}', path=result.path)}")
        for warning in result.warnings:
            console.print(f"[yellow]![/yellow] {warning}")


def _show_options(questionary) -> None:
    """The settings menu: interface language and agent skill."""
    choices = []
    # The variable wins over any choice made here, so the entry would do nothing.
    if not i18n.language_override():
        label = f"{t('wizard.language')}: {i18n.LANGUAGES[i18n.current_language()]}"
        choices.append(questionary.Choice(label, value=_choose_language))
    choices.append(questionary.Choice(t("skill.menu"), value=_manage_skill))
    action = _select(questionary, t("wizard.options"), _with_back(questionary, choices))
    if action is not None and action is not BACK:
        action(questionary)


def _ask_wordmark(questionary, default: str) -> str | None:
    """The logo text. Ctrl+O opens the options menu and keeps what was typed."""
    from prompt_toolkit.key_binding import KeyBindings

    while True:
        typed: list[str] = []
        bindings = KeyBindings()

        @bindings.add("c-o", eager=True)
        def _(event, typed=typed):
            typed.append(event.app.current_buffer.text)
            event.app.erase_when_done = True
            event.app.exit(result="")

        answer = _text(
            questionary,
            t("wizard.logo_text"),
            default=default,
            instruction=t("wizard.options_hint"),
            key_bindings=bindings,
        )
        if not typed:
            return answer
        default = typed[0]
        _show_options(questionary)


STEPS = ("wordmark", "font", "stops", "mode", "orientation", "seed", "action")


def run() -> None:
    """Guía una selección y exporta sólo después de que la persona confirme.

    Each step after the text offers "← Volver", which goes back one step and keeps
    what was already chosen as the default. Ctrl-C ends the wizard at any step.
    """
    try:
        import questionary
    except ImportError:
        console.print(t("wizard.no_questionary"))
        return

    from .logo import render_logo

    render_logo()
    console.print()
    _show_title()

    state: dict = {"seed": 0}
    measured: dict[str, list] = {}
    step = 0
    going_back = False
    while True:
        name = STEPS[step]
        if name == "seed" and state.get("mode") != "noise":
            # Only noise uses a seed: skip the step in both directions.
            step += -1 if going_back else 1
            continue

        if name == "wordmark":
            answer = _ask_wordmark(questionary, state.get("wordmark", ""))
            if answer is None:
                return
            if answer != state.get("wordmark"):
                state.pop("font", None)
            state["wordmark"] = answer
        elif name == "font":
            wordmark = state["wordmark"]
            if wordmark not in measured:
                with console.status(t("wizard.measuring")):
                    measured[wordmark] = art.classify(wordmark)
            answer = _choose_font(
                questionary, wordmark, measured[wordmark], current_font=state.get("font")
            )
            if answer is None:
                return
            if answer is not BACK:
                state["font"] = answer
                state["logo"] = art.render(wordmark, answer)
        elif name == "stops":
            answer = _ask_stops(questionary, state.get("stops"))
            if answer is None:
                return
            if answer is not BACK:
                state["stops"] = answer
                state["ramp"] = ramp_from_stops(answer)
        elif name == "mode":
            _show_ramp_preview(state["logo"], state["ramp"])
            _show_mode_previews(state["logo"], list(reversed(state["ramp"])))
            answer = _select(
                questionary,
                t("wizard.gradient_mode"),
                _with_back(
                    questionary,
                    [
                        questionary.Choice(f"{mode} · {description}", value=mode)
                        for mode, description in colorize.describe()
                    ],
                ),
                default=state.get("mode"),
            )
            if answer is None:
                return
            if answer is not BACK:
                state["mode"] = answer
        elif name == "orientation":
            _show_orientation_previews(state["logo"], state["ramp"], state["mode"])
            answer = _select(
                questionary,
                t("wizard.gradient_direction"),
                _with_back(
                    questionary,
                    [
                        questionary.Choice(t("wizard.light_to_dark"), value=False),
                        questionary.Choice(t("wizard.dark_to_light"), value=True),
                    ],
                ),
                default=state.get("dark_to_light"),
            )
            if answer is None:
                return
            if answer is not BACK:
                state["dark_to_light"] = answer
        elif name == "seed":
            answer = _ask_seed(questionary, state["seed"])
            if answer is None:
                return
            if answer is not BACK:
                state["seed"] = answer
        else:  # action
            selection = Selection(
                state["wordmark"],
                state["font"],
                state["ramp"],
                state["mode"],
                state["dark_to_light"],
                state["seed"] if state["mode"] == "noise" else 0,
            )
            _show_preview(selection)
            answer = _select(
                questionary,
                t("wizard.next_step"),
                _with_back(
                    questionary,
                    [
                        questionary.Choice(t("wizard.export"), value="export"),
                        questionary.Choice(t("wizard.cancel"), value="cancel"),
                    ],
                ),
            )
            if answer is None or answer == "cancel":
                console.print(f"[yellow]{t('wizard.cancelled')}[/yellow]")
                return
            if answer == "export":
                result = _export(questionary, selection, state["logo"])
                if result is None:
                    console.print(f"[yellow]{t('wizard.cancelled')}[/yellow]")
                    return
                if result is True:
                    return
                continue  # BACK from the export prompts: show the last step again

        going_back = answer is BACK
        step += -1 if going_back else 1
