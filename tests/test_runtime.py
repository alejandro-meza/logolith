"""Public rendering and ejected runtime contracts."""

import ast
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tokenize
from pathlib import Path

import pytest
from rich.console import Console
from typer.testing import CliRunner

from logolith import art, colorize, runtime, scaffold
from logolith.cli import app

FIXTURES = Path(__file__).parent / "fixtures" / "eject"
COLORS = ["#3cff3c", "#008000"]
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("font", "mode"),
    [("smblock", mode) for mode in colorize.MODES] + [("slant", "zones")],
)
def test_eject_without_runtime_is_byte_identical(tmp_path, font, mode):
    module = tmp_path / "logo.py"
    readme = tmp_path / "README.md"
    args = [
        "eject",
        "demo",
        "--package",
        "demo_cli",
        "--colors",
        ",".join(COLORS),
        "--font",
        font,
        "--mode",
        mode,
        "-o",
        str(module),
        "--readme-out",
        str(readme),
    ]
    if mode == "noise":
        args += ["--seed", "3"]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    fixture = FIXTURES / f"{font}_{mode}"
    assert module.read_bytes() == (fixture / "module.py.txt").read_bytes()
    assert readme.read_bytes() == (fixture / "README.md").read_bytes()


def test_runtime_api_version():
    assert type(runtime.API_VERSION) is int
    assert runtime.API_VERSION == 1


def test_runtime_catalogues():
    assert {"slant", "standard", "smblock"} <= set(runtime.fonts())
    assert runtime.fonts() == art.available_fonts()
    assert runtime.modes() == list(colorize.MODES)


@pytest.mark.parametrize("mode", colorize.MODES)
def test_runtime_matches_sheet(mode):
    actual = runtime.render("demo", font="slant", colors=COLORS, mode=mode, seed=3)
    expected = colorize.render(art.render("demo", "slant"), COLORS, mode, seed=3)
    assert actual.plain == expected.plain
    assert actual.spans == expected.spans


def test_runtime_defaults():
    actual = runtime.render("demo", font="slant", colors=COLORS)
    expected = runtime.render("demo", font="slant", colors=COLORS, mode="zones", seed=0)
    assert actual.plain == expected.plain
    assert actual.spans == expected.spans


@pytest.mark.parametrize(
    ("selection", "rejected"),
    [
        ({"font": "no-such-font"}, "no-such-font"),
        ({"font": "runic"}, "runic"),
        ({"font": "c2______"}, "c2______"),
        ({"mode": "spiral"}, "spiral"),
        ({"colors": []}, "[]"),
    ],
)
def test_runtime_rejects_invalid_selection_without_output(selection, rejected, capsys):
    options = {"font": "slant", "colors": COLORS, **selection}
    with pytest.raises(ValueError) as error:
        runtime.render("demo", **options)
    assert rejected in str(error.value)
    assert capsys.readouterr() == ("", "")


def test_runtime_translates_font_load_failure(monkeypatch, capsys):
    def fail_to_load(*args, **kwargs):
        raise RuntimeError("Broken font data")

    monkeypatch.setattr(art.pyfiglet, "figlet_format", fail_to_load)
    with pytest.raises(ValueError, match="slant"):
        runtime.render("demo", font="slant", colors=COLORS)
    assert capsys.readouterr() == ("", "")


def test_runtime_checks_blank_render_per_wordmark(monkeypatch):
    def render_wordmark(text, **kwargs):
        return " " if text == "blank" else "drawn"

    monkeypatch.setattr(art.pyfiglet, "figlet_format", render_wordmark)
    with pytest.raises(ValueError, match="runic"):
        runtime.render("blank", font="runic", colors=COLORS)
    assert runtime.render("visible", font="runic", colors=COLORS).plain == "drawn"
    assert "runic" in runtime.fonts()


def test_runtime_import_does_not_load_cli(tmp_path):
    # -I ignores PYTHONPATH, so expose the checkout explicitly in the child.
    code = (
        f"import sys; sys.path.insert(0, {str(ROOT)!r}); "
        "import logolith.runtime; "
        "assert 'typer' not in sys.modules; "
        "assert 'questionary' not in sys.modules; "
        "assert 'logolith.cli' not in sys.modules; "
        "assert 'logolith.wizard' not in sys.modules"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
        check=True,
    )
    assert (result.stdout, result.stderr) == ("", "")


def runtime_module(*, font="smblock", mode="zones", seed=3, wordmark="demo"):
    return scaffold.build_module(
        art.render(wordmark, font),
        package="demo_cli",
        colors=COLORS,
        font=font,
        mode=mode,
        seed=seed,
        wordmark=wordmark,
        runtime=True,
    )


@pytest.mark.parametrize("selection", [{}, {"font": "slant"}, {"wordmark": "demo"}])
def test_runtime_module_requires_wordmark_and_font(selection):
    with pytest.raises(ValueError, match=r"wordmark.*font"):
        scaffold.build_module("art", package="demo_cli", colors=COLORS, runtime=True, **selection)


@pytest.mark.parametrize("font", ["smblock", "slant", "ascii12"])
def test_runtime_module_preserves_constants_and_fallback(font):
    namespace = {}
    exec(compile(runtime_module(font=font), "logo.py", "exec"), namespace)
    assert namespace["WORDMARK"] == "demo"
    assert namespace["FONT"] == font
    assert namespace["MODE"] == "zones"
    assert namespace["SEED"] == 3
    assert namespace["COLORS"] == COLORS
    assert namespace["RUNTIME_API"] == 1
    assert namespace["_FALLBACK"] == art.render("demo", font) + "\n"


@pytest.mark.parametrize("mode", colorize.MODES)
def test_runtime_module_rejects_empty_palette_like_the_api(mode):
    namespace: dict = {}
    exec(compile(runtime_module(mode=mode), "logo.py", "exec"), namespace)
    with pytest.raises(ValueError):
        namespace["build_logo_text"](namespace["display_logo"](), [])
    with pytest.raises(ValueError):
        runtime.render("demo", font="smblock", colors=[], mode=mode)


@pytest.fixture
def run_ejected(tmp_path):
    """Run generated code with only explicitly exposed third-party packages."""

    def run(module_src, code, *, with_logolith):
        package = tmp_path / "demo_cli"
        logo_package = package / "logo"
        logo_package.mkdir(parents=True, exist_ok=True)
        (package / "__init__.py").touch()
        (logo_package / "__init__.py").write_text(module_src, encoding="utf-8")
        dependencies = tmp_path / "dependencies"
        dependencies.mkdir(exist_ok=True)
        names = ["rich", "pygments", "markdown_it", "mdurl", "typing_extensions"]
        if with_logolith:
            names.append("pyfiglet")
        for name in names:
            spec = importlib.util.find_spec(name)
            if spec is None:
                continue
            source = Path(spec.origin)
            source = source.parent if spec.submodule_search_locations else source
            target = dependencies / source.name
            if not target.exists():
                target.symlink_to(source, target_is_directory=source.is_dir())
        paths = [str(tmp_path), str(dependencies)]
        if with_logolith:
            paths.append(str(ROOT))
        bootstrap = f"""
import contextlib
import importlib.util
import io
import json
import sys
import warnings
from functools import partial

sys.path[:0] = {paths!r}
assert (importlib.util.find_spec("logolith") is not None) == {with_logolith!r}
import rich.console
rich.console.Console = partial(
    rich.console.Console, force_terminal=True, width=120,
    color_system="truecolor", no_color=False,
)
stdout, stderr = io.StringIO(), io.StringIO()
with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        from demo_cli import logo
        exec(compile({code!r}, "ejected_call.py", "exec"))
print(json.dumps({{
    "stdout": stdout.getvalue(), "stderr": stderr.getvalue(),
    "warnings": [{{"category": w.category.__name__, "message": str(w.message),
                  "filename": w.filename}} for w in caught],
}}))
"""
        # -S also disables editable-install .pth hooks; -B avoids stale bytecode
        # when two generated variants are compared in the same temporary package.
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", bootstrap],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        assert result.stderr == ""
        return json.loads(result.stdout)

    return run


def test_ejected_helper_captures_output_and_warnings(run_ejected):
    result = run_ejected(
        runtime_module(),
        'print("output"); print("error", file=sys.stderr); '
        'warnings.warn("example warning", RuntimeWarning)',
        with_logolith=False,
    )
    assert result["stdout"] == "output\n"
    assert result["stderr"] == "error\n"
    assert result["warnings"] == [
        {
            "category": "RuntimeWarning",
            "message": "example warning",
            "filename": "ejected_call.py",
        }
    ]


@pytest.mark.parametrize("mode", colorize.MODES)
@pytest.mark.parametrize("with_logolith", [False, True])
def test_ejected_defaults_match_frozen_without_import(run_ejected, mode, with_logolith):
    frozen = (FIXTURES / f"smblock_{mode}" / "module.py.txt").read_text(encoding="utf-8")
    code = "logo.render_logo(); assert 'logolith' not in sys.modules"
    expected = run_ejected(frozen, code, with_logolith=with_logolith)
    actual = run_ejected(runtime_module(mode=mode), code, with_logolith=with_logolith)
    assert actual == expected
    assert actual["stdout"]
    assert "\x1b[" in actual["stdout"]
    assert actual["stderr"] == ""
    assert actual["warnings"] == []


def sheet_output(*, font="smblock", colors=COLORS, mode="zones", seed=3):
    output = io.StringIO()
    console = Console(
        file=output, force_terminal=True, width=120, color_system="truecolor", no_color=False
    )
    console.print(
        colorize.render(art.render("demo", font), colors, mode, seed=seed),
        highlight=False,
        soft_wrap=False,
    )
    return output.getvalue()


@pytest.mark.parametrize("mode", colorize.MODES)
def test_ejected_palette_works_without_logolith(run_ejected, mode):
    colors = ["#ff0000", "#0000ff"]
    actual = run_ejected(
        runtime_module(mode=mode),
        f"logo.render_logo(colors={colors!r}); assert 'logolith' not in sys.modules",
        with_logolith=False,
    )
    assert actual == {
        "stdout": sheet_output(colors=colors, mode=mode),
        "stderr": "",
        "warnings": [],
    }


@pytest.mark.parametrize("mode", colorize.MODES)
def test_ejected_font_and_mode_match_sheet(run_ejected, mode):
    actual = run_ejected(
        runtime_module(),
        f"logo.render_logo(font='standard', mode={mode!r}, seed=7)",
        with_logolith=True,
    )
    assert actual == {
        "stdout": sheet_output(font="standard", mode=mode, seed=7),
        "stderr": "",
        "warnings": [],
    }


@pytest.mark.parametrize("mode", colorize.MODES)
@pytest.mark.parametrize("with_logolith", [False, True])
def test_ejected_equal_selection_never_loads_runtime(run_ejected, mode, with_logolith):
    actual = run_ejected(
        runtime_module(mode=mode),
        "logo.render_logo(font=logo.FONT, mode=logo.MODE, seed=logo.SEED, colors=logo.COLORS); "
        "assert 'logolith' not in sys.modules",
        with_logolith=with_logolith,
    )
    assert actual == {"stdout": sheet_output(mode=mode), "stderr": "", "warnings": []}


@pytest.mark.parametrize("mode", [mode for mode in colorize.MODES if mode != "noise"])
def test_ejected_seed_is_ignored_outside_noise(run_ejected, mode):
    actual = run_ejected(
        runtime_module(mode=mode),
        "logo.render_logo(seed=99); assert 'logolith' not in sys.modules",
        with_logolith=False,
    )
    assert actual == {"stdout": sheet_output(mode=mode), "stderr": "", "warnings": []}


def test_ejected_noise_seed_change_uses_runtime(run_ejected):
    actual = run_ejected(
        runtime_module(mode="noise"), "logo.render_logo(seed=7)", with_logolith=True
    )
    assert actual == {"stdout": sheet_output(mode="noise", seed=7), "stderr": "", "warnings": []}


@pytest.mark.parametrize("selection", [{"font": "standard"}, {"mode": "diagonal"}, {"seed": 7}])
@pytest.mark.parametrize("colors", [None, ["#ff0000", "#0000ff"]])
def test_ejected_unavailable_runtime_warns_and_preserves_frozen(run_ejected, selection, colors):
    actual = run_ejected(
        runtime_module(mode="noise"),
        f"logo.render_logo(colors={colors!r}, **{selection!r})",
        with_logolith=False,
    )
    assert actual["stdout"] == sheet_output(
        mode="noise", colors=COLORS if colors is None else colors
    )
    assert actual["stderr"] == ""
    assert len(actual["warnings"]) == 1
    warning = actual["warnings"][0]
    assert warning["category"] == "RuntimeWarning"
    assert "logolith is missing" in warning["message"]
    assert warning["filename"] == "ejected_call.py"


def test_ejected_incompatible_runtime_warns_and_preserves_frozen(run_ejected):
    code = """
from pathlib import Path
fake = Path("fake_runtime")
(fake / "logolith").mkdir(parents=True)
(fake / "logolith" / "__init__.py").touch()
(fake / "logolith" / "runtime.py").write_text("API_VERSION = 2\\n", encoding="utf-8")
sys.path.insert(0, str(fake.resolve()))
logo.render_logo(mode="noise", colors=["#ff0000", "#0000ff"])
assert not logo.runtime_available()
assert logo.available_fonts() == [logo.FONT]
assert logo.available_modes() == [logo.MODE]
"""
    actual = run_ejected(runtime_module(), code, with_logolith=False)
    assert actual["stdout"] == sheet_output(colors=["#ff0000", "#0000ff"])
    assert actual["stderr"] == ""
    assert len(actual["warnings"]) == 1
    warning = actual["warnings"][0]
    assert warning["category"] == "RuntimeWarning"
    assert "found 2" in warning["message"]
    assert "expected 1" in warning["message"]


@pytest.mark.parametrize(
    ("selection", "rejected"),
    [
        ({"font": "no-such-font"}, "no-such-font"),
        ({"font": "runic"}, "runic"),
        ({"font": "c2______"}, "c2______"),
        ({"mode": "spiral"}, "spiral"),
        ({"font": "standard", "colors": []}, "[]"),
    ],
)
def test_ejected_invalid_selection_prints_nothing(run_ejected, selection, rejected):
    code = f"""
try:
    logo.render_logo(**{selection!r})
except ValueError as exc:
    assert {rejected!r} in str(exc)
else:
    raise AssertionError("Expected ValueError")
"""
    actual = run_ejected(runtime_module(), code, with_logolith=True)
    assert actual == {"stdout": "", "stderr": "", "warnings": []}


@pytest.mark.parametrize("with_logolith", [False, True])
def test_ejected_capabilities_cache_runtime_lookup(run_ejected, with_logolith):
    expected_fonts = runtime.fonts() if with_logolith else ["smblock"]
    expected_modes = runtime.modes() if with_logolith else ["zones"]
    code = f"""
import builtins
assert logo.runtime_available() is {with_logolith!r}
original_import = builtins.__import__
def forbid_runtime_reimport(name, *args, **kwargs):
    assert name != "logolith", "Runtime lookup was not cached"
    return original_import(name, *args, **kwargs)
builtins.__import__ = forbid_runtime_reimport
assert logo.runtime_available() is {with_logolith!r}
assert logo.available_fonts() == {expected_fonts!r}
assert logo.available_modes() == {expected_modes!r}
"""
    actual = run_ejected(runtime_module(), code, with_logolith=with_logolith)
    assert actual == {"stdout": "", "stderr": "", "warnings": []}


@pytest.mark.parametrize("use_manifest", [False, True])
def test_eject_runtime_records_resolved_selection(tmp_path, use_manifest):
    runner = CliRunner()
    args = ["eject", "--package", "demo_cli", "--runtime"]
    if use_manifest:
        manifest = tmp_path / "manifest.json"
        result = runner.invoke(
            app,
            [
                "sheet",
                "demo",
                "--font",
                "slant",
                "--blend",
                "#008000:#3cff3c",
                "--mode",
                "noise",
                "--seed",
                "7",
                "--no-color",
                "--manifest",
                str(manifest),
            ],
        )
        assert result.exit_code == 0, result.output
        args += ["--manifest", str(manifest), "--pick", "1"]
    else:
        args += [
            "demo",
            "--font",
            "slant",
            "--mode",
            "noise",
            "--seed",
            "7",
            "--colors",
            ",".join(COLORS),
        ]
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    assert "RUNTIME_API = 1" in result.stdout
    assert "optional extra" in " ".join(result.stderr.split())
    namespace = {}
    exec(compile(result.stdout, "logo.py", "exec"), namespace)
    assert namespace["WORDMARK"] == "demo"
    assert namespace["FONT"] == "slant"
    assert namespace["MODE"] == "noise"
    assert namespace["SEED"] == 7
    assert namespace["_FALLBACK"] == art.render("demo", "slant") + "\n"
    if use_manifest:
        selected = json.loads(manifest.read_text(encoding="utf-8"))["variants"][0]
        assert namespace["COLORS"] == selected["gradient_left_to_right"]
    else:
        assert namespace["COLORS"] == COLORS


def test_eject_runtime_guide_explains_optional_extra(tmp_path):
    readme = tmp_path / "README.md"
    result = CliRunner().invoke(
        app,
        [
            "eject",
            "demo",
            "--package",
            "demo_cli",
            "--colors",
            "#3cff3c",
            "--runtime",
            "--readme-out",
            str(readme),
        ],
    )
    assert result.exit_code == 0, result.output
    guide = readme.read_text(encoding="utf-8")
    assert '[project.optional-dependencies]\nlogo = ["logolith>=0.3,<1"]' in guide
    assert 'render_logo(colors=["#ff0000", "#0000ff"])' in guide
    assert "with `rich` alone" in guide
    assert "To choose another font or mode" in guide
    assert "--logo-font" in guide
    assert "choices=available_fonts()" in guide
    assert "from demo_cli.logo import available_fonts, render_logo" in guide
    assert "logolith is not on PyPI yet" in guide
    assert "typer and questionary" in guide


SPANISH = re.compile(
    r"[áéíóúñü¿¡]|\b(el|la|los|las|un|una|del|con|sin|por|para|que|cada|arte|paleta|fuente|modo)\b",
    re.IGNORECASE,
)


def module_prose(source):
    """Comments, docstrings and messages of a generated module, without its art."""
    tree = ast.parse(source)
    art_strings = {
        id(node)
        for statement in tree.body
        if isinstance(statement, ast.Assign) and statement.targets[0].id == "_FALLBACK"
        for node in ast.walk(statement)
    }
    strings = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in art_strings
    ]
    comments = [
        token.string
        for token in tokenize.generate_tokens(io.StringIO(source).readline)
        if token.type == tokenize.COMMENT
    ]
    return "\n".join(strings + comments)


def generated_module(mode, with_runtime):
    if with_runtime:
        return runtime_module(mode=mode)
    return scaffold.build_module(
        art.render("demo", "smblock"), package="demo_cli", colors=COLORS, mode=mode, seed=3
    )


@pytest.mark.parametrize("with_runtime", [False, True])
@pytest.mark.parametrize("mode", colorize.MODES)
def test_generated_package_is_in_english(mode, with_runtime):
    prose = module_prose(generated_module(mode, with_runtime))
    guide = scaffold.build_readme("demo_cli", runtime=with_runtime)
    assert not SPANISH.search(prose)
    assert not SPANISH.search(guide)


@pytest.mark.parametrize("with_runtime", [False, True])
def test_generated_package_credits_logolith_without_printing_it(run_ejected, with_runtime):
    url = "https://github.com/alejandro-meza/logolith"
    module = generated_module("zones", with_runtime)
    assert module.splitlines()[0] == f"# Generated with logolith: {url}"
    assert ast.get_docstring(ast.parse(module))
    assert f"[logolith]({url})" in scaffold.build_readme("demo_cli", runtime=with_runtime)
    actual = run_ejected(module, "logo.render_logo()", with_logolith=False)
    assert actual == {"stdout": sheet_output(), "stderr": "", "warnings": []}


def test_guide_without_runtime_omits_the_optional_extra():
    guide = scaffold.build_readme("demo_cli")
    for text in ("optional-dependencies", "runtime_available", "available_fonts", "RuntimeWarning"):
        assert text not in guide


@pytest.mark.parametrize(
    ("language", "text"),
    [("en", "takes a random shade"), ("es", "toma un tono al azar")],
)
def test_mode_descriptions_follow_the_interface_language(monkeypatch, language, text):
    monkeypatch.setenv("LOGOLITH_LANG", language)
    assert [name for name, _ in colorize.describe()] == list(colorize.MODES)
    result = CliRunner().invoke(app, ["modes"])
    assert result.exit_code == 0, result.output
    assert text in result.output
