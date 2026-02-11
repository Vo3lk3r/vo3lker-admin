from __future__ import annotations

import nox

nox.options.error_on_external_run = True
nox.options.sessions = ["lint", "tests", "deptry", "semgrep"]


@nox.session(python="3.12")
def lint(session: nox.Session) -> None:
    session.install("ruff")
    session.run("ruff", "check", "src", "eval", "tests")
    session.run("ruff", "format", "--check", "src", "eval", "tests")


@nox.session(python="3.12")
def tests(session: nox.Session) -> None:
    session.install("-r", "requirements-dev.txt")
    session.run("pytest", "-q", "--timeout=120")


@nox.session(python="3.12")
def deptry(session: nox.Session) -> None:
    session.install("deptry")
    session.run("deptry", ".")


@nox.session(python="3.12")
def semgrep(session: nox.Session) -> None:
    session.install("semgrep")
    session.run("semgrep", "--config", ".semgrep.yml", "--error", "src")


@nox.session(python="3.12")
def coverage_diff(session: nox.Session) -> None:
    session.install("diff-cover")
    session.run("diff-cover", "coverage.xml", "--compare-branch", "origin/main")
