"""The packaged agent skill: its content, and installing and removing it."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
import questionary
from typer.main import get_command
from typer.testing import CliRunner

from logolith import skillinstall, wizard
from logolith.cli import app
from logolith.skillinstall import SkillError

runner = CliRunner()


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.setattr(Path, "home", lambda: folder)
    return folder


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "project"
    folder.mkdir()
    return folder


def text_of_the_skill():
    return {name: data.decode("utf-8") for name, data in skillinstall.packaged_files().items()}


def make_outdated(target):
    """What an older logolith would have left: other content, sealed as installed."""
    (target / "SKILL.md").write_text("older", encoding="utf-8")
    seal = target / skillinstall.SEAL
    installed = skillinstall.content_hash(skillinstall._installed_files(target))
    seal.write_text(f'{{"version": "0.0.1", "hash": "{installed}"}}', encoding="utf-8")


# --- content --------------------------------------------------------------------------


def test_front_matter_names_the_skill():
    skill = text_of_the_skill()["SKILL.md"]
    assert re.match(r"---\nname: ascii-logo\ndescription: >\n(  .+\n)+---\n", skill)


def test_it_only_mentions_commands_and_options_that_exist():
    commands = get_command(app).commands
    joined = "\n".join(text_of_the_skill().values()).replace("\\\n", " ")
    lines = re.findall(r"^logolith (\w+)(.*)$|`logolith (\w+)([^`]*)`", joined, re.MULTILINE)
    assert lines
    for first, rest, second, inline in lines:
        name, arguments = first or second, rest or inline
        options = {o for p in commands[name].params for o in getattr(p, "opts", [])} | {"--help"}
        assert set(re.findall(r"(?<!\S)--?[a-z][a-z-]*", arguments)) <= options, name


def test_it_has_no_local_paths_and_its_references_exist():
    files = text_of_the_skill()
    for content in files.values():
        assert not re.search(r"/mnt/|/home/", content)
        assert set(re.findall(r"references/[\w-]+\.md", content)) <= set(files)


# --- installing and removing -------------------------------------------------------------


@pytest.mark.parametrize("agent", list(skillinstall.AGENT_DIRS))
@pytest.mark.parametrize("scope", skillinstall.SCOPES)
def test_states_from_absent_to_removed(scope, agent, home, project):
    def state():
        return skillinstall.skill_state(scope, project, agent)

    assert state() == "absent"
    result = skillinstall.install(scope, project, agent)
    base = home if scope == "user" else project
    target = base / skillinstall.AGENT_DIRS[agent] / "ascii-logo"
    assert (result.action, Path(result.path), state()) == ("installed", target, "current")
    assert skillinstall.install(scope, project, agent).action == "unchanged"

    make_outdated(target)
    assert state() == "outdated"
    assert skillinstall.install(scope, project, agent).action == "updated"

    (target / "SKILL.md").write_text("mine", encoding="utf-8")
    assert state() == "modified"
    for change in (skillinstall.install, skillinstall.remove):
        with pytest.raises(SkillError, match="--force"):
            change(scope, project, agent)
    assert (target / "SKILL.md").read_text(encoding="utf-8") == "mine"
    assert skillinstall.install(scope, project, agent, force=True).action == "replaced"

    assert skillinstall.remove(scope, project, agent).action == "removed"
    assert state() == "absent"
    assert skillinstall.remove(scope, project, agent).action == "absent"


def test_it_never_touches_a_link_or_a_folder_that_is_not_a_skill(home, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "SKILL.md").write_text("keep", encoding="utf-8")
    target = home / ".claude/skills/ascii-logo"
    target.parent.mkdir(parents=True)
    target.symlink_to(elsewhere)
    for change in (skillinstall.install, skillinstall.remove):
        with pytest.raises(SkillError):
            change("user", force=True)
    assert (elsewhere / "SKILL.md").read_text(encoding="utf-8") == "keep"

    target.unlink()
    target.mkdir()
    (target / "notes.txt").write_text("keep", encoding="utf-8")
    for change in (skillinstall.install, skillinstall.remove):
        with pytest.raises(SkillError):
            change("user", force=True)
    assert (target / "notes.txt").exists()


def test_removing_keeps_the_other_skills(project):
    skillinstall.install("project", project)
    other = project / ".claude/skills/other"
    other.mkdir()
    skillinstall.remove("project", project)
    assert other.is_dir()


def test_it_warns_when_git_does_not_ignore_the_skill(project):
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    assert "git does not ignore" in skillinstall.install("project", project).warnings[0]
    (project / ".gitignore").write_text(".claude/skills/\n", encoding="utf-8")
    assert skillinstall.install("project", project).warnings == ()


# --- commands ------------------------------------------------------------------------------


def test_commands(project, home):
    path = ["--path", str(project)]
    result = runner.invoke(app, ["skill", "install", "--project", *path, "--agent", "codex"])
    assert result.exit_code == 0, result.output
    assert (project / ".codex/skills/ascii-logo/SKILL.md").is_file()

    result = runner.invoke(app, ["skill", "status", *path, "--agent", "codex"])
    assert "user: not installed" in result.output
    assert "project: up to date" in result.output

    result = runner.invoke(app, ["skill", "remove", "--project", *path, "--agent", "codex"])
    assert result.exit_code == 0, result.output
    assert not (project / ".codex/skills").exists()

    result = runner.invoke(app, ["skill", "path"])
    assert (Path(result.output.strip()) / "SKILL.md").is_file()


@pytest.mark.parametrize("scope", [[], ["--project", "--user"], ["--user", "--path", "."]])
@pytest.mark.parametrize("command", ["install", "remove"])
def test_commands_need_one_scope(command, scope, home):
    assert runner.invoke(app, ["skill", command, *scope]).exit_code == 1
    assert not (home / ".claude").exists()


# --- the wizard menu -------------------------------------------------------------------------


def test_the_wizard_menu_asks_before_discarding_an_edited_skill(project, monkeypatch):
    monkeypatch.chdir(project)
    monkeypatch.setattr(wizard, "repository_root", lambda _: project)
    picks = [("replace", "project"), ("remove", "project"), None]
    monkeypatch.setattr(wizard, "_select", lambda *_, **__: picks.pop(0))
    answers = [False, True]
    monkeypatch.setattr(wizard, "_confirm", lambda *_: answers.pop(0))

    skillinstall.install("project", project)
    edited = project / ".claude/skills/ascii-logo/SKILL.md"
    edited.write_text("mine", encoding="utf-8")
    seen = []
    monkeypatch.setattr(skillinstall, "install", lambda *_, **__: seen.append("install"))
    wizard._manage_skill(questionary)
    assert answers == [], "both actions must ask"
    assert seen == [], "a refusal must not install"
    assert not edited.exists(), "a confirmation must remove"
