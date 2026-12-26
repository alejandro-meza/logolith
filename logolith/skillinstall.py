"""Install, inspect and remove the packaged skill for coding agents.

The skill is one folder, ``skills/ascii-logo/``, under the skills directory of an agent,
either in the home folder (scope ``user``) or in a project (scope ``project``). Next
to the installed files goes a seal with the logolith version and the hash of what was
installed, which tells an older untouched copy (``outdated``) from a hand-edited one
(``modified``).

The skills directory is resolved first, and the folder inside it must be a real
directory, never a symlink. Removing a project skill can also prune its empty
skills directory.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from contextlib import suppress
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any

from . import __version__
from .i18n import t

SKILL_NAME = "ascii-logo"
SEAL = ".logolith-skill.json"

SCOPES = ("user", "project")
# Skills directory of each agent, relative to the home folder or to the project.
AGENT_DIRS = {"claude": ".claude/skills", "codex": ".codex/skills"}
DEFAULT_AGENT = "claude"

ABSENT, CURRENT, OUTDATED, MODIFIED = "absent", "current", "outdated", "modified"
STATES = (ABSENT, CURRENT, OUTDATED, MODIFIED)

_IGNORED_NAMES = {"__pycache__"}


class SkillError(Exception):
    """The skill could not be installed, removed or read. Its text is for the user."""


@dataclass(frozen=True)
class SkillResult:
    """Outcome of ``install`` or ``remove``."""

    # install: "installed" | "updated" | "replaced" | "unchanged"; remove: "removed" | "absent"
    action: str
    scope: str
    agent: str
    path: str  # the skill folder
    previous: str  # state before the call
    state: str  # state after the call
    warnings: tuple[str, ...] = ()


# --------------------------------------------------------------------------- packaged skill


def packaged_skill_dir() -> Any:
    """The skill folder shipped inside the package."""
    return files("logolith").joinpath("skill", SKILL_NAME)


def _walk_packaged(node: Any, prefix: str, found: dict[str, bytes]) -> None:
    for child in sorted(node.iterdir(), key=lambda item: item.name):
        if child.name in _IGNORED_NAMES:
            continue
        rel = f"{prefix}{child.name}"
        if child.is_dir():
            _walk_packaged(child, f"{rel}/", found)
        else:
            found[rel] = child.read_bytes()


def packaged_files() -> dict[str, bytes]:
    """Every file of the packaged skill: POSIX relative path -> content."""
    found: dict[str, bytes] = {}
    _walk_packaged(packaged_skill_dir(), "", found)
    return found


def content_hash(content: dict[str, bytes]) -> str:
    """One hash for a set of files; names and contents are length-prefixed, so unambiguous."""
    digest = hashlib.sha256()
    for rel in sorted(content):
        name = rel.encode("utf-8", "surrogateescape")
        data = content[rel]
        digest.update(len(name).to_bytes(8, "big") + name)
        digest.update(len(data).to_bytes(8, "big") + data)
    return f"sha256:{digest.hexdigest()}"


def packaged_hash() -> str:
    return content_hash(packaged_files())


# --------------------------------------------------------------------------- locations


def _check_scope_agent(scope: str, agent: str) -> None:
    if scope not in SCOPES:
        raise ValueError(f"Unknown scope: {scope!r}")
    if agent not in AGENT_DIRS:
        raise ValueError(f"Unknown agent: {agent!r}")


def skills_dir(
    scope: str,
    project_path: str | os.PathLike[str] | None = None,
    agent: str = DEFAULT_AGENT,
) -> Path:
    """The resolved skills directory of ``agent`` for ``scope`` (it may not exist yet)."""
    # Resolved once, here: the skill folder is then addressed by its plain name inside it,
    # so no later step can be led elsewhere by a symlink in the way.
    return Path(os.path.realpath(_skills_path(scope, project_path, agent)))


def _skills_path(scope: str, project_path: str | os.PathLike[str] | None, agent: str) -> Path:
    _check_scope_agent(scope, agent)
    if scope == "user":
        base = Path.home()
    else:
        base = Path(project_path) if project_path is not None else Path.cwd()
        if not base.is_dir():
            raise SkillError(t("skill.project_not_found", path=base))
    return base / AGENT_DIRS[agent]


def skill_dir(
    scope: str,
    project_path: str | os.PathLike[str] | None = None,
    agent: str = DEFAULT_AGENT,
) -> Path:
    """Where the skill is, or would be, installed."""
    return skills_dir(scope, project_path, agent) / SKILL_NAME


# --------------------------------------------------------------------------- state


def _installed_files(target: Path) -> dict[str, bytes]:
    """What is inside an installed skill folder, the seal aside. Follows no symlink."""
    found: dict[str, bytes] = {}
    stack = [(target, "")]
    while stack:
        folder, prefix = stack.pop()
        with os.scandir(folder) as scan:
            entries = sorted(scan, key=lambda entry: entry.name)
        for entry in entries:
            rel = f"{prefix}{entry.name}"
            if entry.is_symlink():
                # Never the same as a packaged file, so a link always reads as an edit.
                found[rel] = b"\0symlink\0" + os.fsencode(os.readlink(entry.path))
            elif entry.is_dir(follow_symlinks=False):
                if entry.name not in _IGNORED_NAMES:
                    stack.append((Path(entry.path), f"{rel}/"))
            elif entry.is_file(follow_symlinks=False):
                if rel != SEAL:
                    found[rel] = Path(entry.path).read_bytes()
            else:
                found[rel] = b"\0special\0"
    return found


def _read_seal(target: Path) -> dict[str, str] | None:
    seal = target / SEAL
    if seal.is_symlink() or not seal.is_file():
        return None
    try:
        data = json.loads(seal.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("hash"), str):
        return None
    return {"hash": data["hash"], "version": str(data.get("version", ""))}


def _is_real_dir(target: Path) -> bool:
    return target.is_dir() and not target.is_symlink()


def _state_of(target: Path) -> str:
    if not os.path.lexists(target):
        return ABSENT
    if not _is_real_dir(target):
        return MODIFIED
    try:
        installed = content_hash(_installed_files(target))
    except OSError:
        return MODIFIED
    if installed == packaged_hash():
        return CURRENT
    seal = _read_seal(target)
    if seal is not None and seal["hash"] == installed:
        return OUTDATED
    return MODIFIED


def skill_state(
    scope: str,
    project_path: str | os.PathLike[str] | None = None,
    agent: str = DEFAULT_AGENT,
) -> str:
    """``absent``, ``current``, ``outdated`` or ``modified``. Reads only."""
    return _state_of(skill_dir(scope, project_path, agent))


def installed_version(
    scope: str,
    project_path: str | os.PathLike[str] | None = None,
    agent: str = DEFAULT_AGENT,
) -> str | None:
    """The logolith version that installed the skill, when its seal says so."""
    target = skill_dir(scope, project_path, agent)
    if not _is_real_dir(target):
        return None
    seal = _read_seal(target)
    return (seal["version"] or None) if seal else None


# --------------------------------------------------------------------------- writing


def _check_replaceable(target: Path) -> None:
    """Refuse to replace or delete anything that is not a skill folder of ours."""
    if not _is_real_dir(target):
        raise SkillError(t("skill.not_a_folder", path=target))
    if not (target / SEAL).is_file() and not (target / "SKILL.md").is_file():
        raise SkillError(t("skill.foreign_folder", path=target))


def _delete_folder(folder: Path, parent: Path, name: str) -> None:
    """Delete ``parent/name``, and only that: a real directory directly under ``parent``."""
    if folder != parent / name or folder.parent != parent or not _is_real_dir(folder):
        raise SkillError(t("skill.not_a_folder", path=folder))
    # rmtree removes the links it finds, never what they point to, and refuses a link on top.
    shutil.rmtree(folder)


def _cannot_write(parent: Path, err: OSError) -> SkillError:
    """What the user gets when the system refuses a change under ``parent``."""
    return SkillError(t("skill.cannot_write", path=parent, reason=err.strerror or str(err)))


def _git_env() -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def _ignore_warnings(project: Path, target: Path, rule: str) -> tuple[str, ...]:
    """A warning when ``project`` is in a git repo that does not ignore the skill."""
    probe = os.fspath(target / "SKILL.md")
    try:
        inside = subprocess.run(
            ["git", "-C", os.fspath(project), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            env=_git_env(),
            check=False,
        )
        if inside.returncode != 0 or inside.stdout.strip() != b"true":
            return ()
        ignored = subprocess.run(
            ["git", "-C", os.fspath(project), "check-ignore", "-q", "--", probe],
            capture_output=True,
            env=_git_env(),
            check=False,
        )
    except OSError:
        return ()
    # 0: ignored. 1: not ignored. Anything else (the folder is outside the repo, say): unknown.
    if ignored.returncode != 1:
        return ()
    return (t("skill.not_ignored", path=target.parent, rule=rule),)


def _write_tree(folder: Path, content: dict[str, bytes], seal: dict[str, str]) -> None:
    for rel, data in content.items():
        path = folder.joinpath(*rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (folder / SEAL).write_text(json.dumps(seal, indent=2) + "\n", encoding="utf-8")


def _put_in_place(
    parent: Path, target: Path, previous: str, content: dict[str, bytes], seal: dict[str, str]
) -> None:
    parent.mkdir(parents=True, exist_ok=True)
    # Built next to the destination and renamed into place: a reader never sees half a skill.
    staging = Path(tempfile.mkdtemp(prefix=f".{SKILL_NAME}-new-", dir=parent))
    try:
        _write_tree(staging, content, seal)
        if previous == ABSENT:
            os.rename(staging, target)
        else:
            old_name = f".{SKILL_NAME}-old-{staging.name.rsplit('-', 1)[-1]}"
            old = parent / old_name
            os.rename(target, old)
            try:
                os.rename(staging, target)
            except OSError:
                os.rename(old, target)
                raise
            _delete_folder(old, parent, old_name)
    finally:
        if staging.is_dir() and not staging.is_symlink():
            shutil.rmtree(staging, ignore_errors=True)


def install(
    scope: str,
    project_path: str | os.PathLike[str] | None = None,
    agent: str = DEFAULT_AGENT,
    *,
    force: bool = False,
) -> SkillResult:
    """Copy the packaged skill to its folder.

    An identical copy is left alone, an ``outdated`` one is updated, and a ``modified``
    one is replaced only with ``force`` (``SkillError`` otherwise).
    """
    parent = skills_dir(scope, project_path, agent)
    target = parent / SKILL_NAME
    previous = _state_of(target)
    warnings: tuple[str, ...] = ()
    if scope == "project":
        project = Path(project_path) if project_path is not None else Path.cwd()
        warnings = _ignore_warnings(project, target, f"{AGENT_DIRS[agent]}/")

    def result(action: str, state: str) -> SkillResult:
        return SkillResult(action, scope, agent, str(target), previous, state, warnings)

    if previous == CURRENT:
        return result("unchanged", CURRENT)
    if previous != ABSENT:
        _check_replaceable(target)
        if previous == MODIFIED and not force:
            raise SkillError(t("skill.modified", path=target))

    content = packaged_files()
    seal = {"version": __version__, "hash": content_hash(content)}
    try:
        _put_in_place(parent, target, previous, content, seal)
    except OSError as err:
        # E.g. `.claude` is a file, or the project is read-only.
        raise _cannot_write(parent, err) from err

    action = {ABSENT: "installed", OUTDATED: "updated", MODIFIED: "replaced"}[previous]
    return result(action, _state_of(target))


def remove(
    scope: str,
    project_path: str | os.PathLike[str] | None = None,
    agent: str = DEFAULT_AGENT,
    *,
    force: bool = False,
) -> SkillResult:
    """Delete the installed skill and prune its skills directory if empty in project scope.

    A ``modified`` skill needs ``force``. Something that is not a skill folder (a symlink,
    a file, a folder without ``SKILL.md`` or seal) is refused even with ``force``.
    """
    skills = _skills_path(scope, project_path, agent)
    parent = Path(os.path.realpath(skills))
    target = parent / SKILL_NAME
    previous = _state_of(target)
    if previous == ABSENT:
        return SkillResult("absent", scope, agent, str(target), previous, ABSENT)
    _check_replaceable(target)
    if previous == MODIFIED and not force:
        raise SkillError(t("skill.modified", path=target))
    try:
        _delete_folder(target, parent, SKILL_NAME)
    except OSError as err:
        raise _cannot_write(parent, err) from err
    if scope == "project" and Path(os.path.abspath(skills)) == parent:
        # rmdir will keep a directory with other entries and will not follow a link.
        with suppress(OSError):
            parent.rmdir()
    return SkillResult("removed", scope, agent, str(target), previous, ABSENT)
