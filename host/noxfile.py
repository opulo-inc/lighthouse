# /// script
# dependencies = ["nox"]
# ///

from __future__ import annotations

import nox

nox.needs_version = ">=2025.5.1"
nox.options.default_venv_backend = "uv|virtualenv"
nox.options.sessions = ["lint", "test"]


@nox.session(python=False)
def uv(session: nox.Session) -> None:
    session.run("which", "uv")
    session.run("uv", "--version")


@nox.session(python=False)
def tests(session: nox.Session) -> None:
    args = session.posargs or ["src"]
    session.run("uv", "run", "--", "pytest", *args)


@nox.session(python=False)
def lint(session: nox.Session) -> None:
    session.notify("style")
    session.notify("typing")


@nox.session(python=False)
def style(session: nox.Session) -> None:
    args = session.posargs or ["src"]
    session.run("uv", "run", "--", "ruff", "check", *args)


@nox.session(python=False)
def format(session: nox.Session) -> None:
    args = session.posargs or ["src"]
    session.run("uv", "run", "--", "ruff", "format", *args)


@nox.session(python=False)
def typing(session: nox.Session) -> None:
    session.run("uv", "run", "--", "pyright", *session.posargs)


if __name__ == "__main__":
    nox.main()
