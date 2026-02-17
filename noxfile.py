from __future__ import annotations

import nox

nox.options.error_on_external_run = True
nox.options.sessions = ["lint", "tests", "deptry", "semgrep", "schemathesis"]


@nox.session
def lint(session: nox.Session) -> None:
    session.install("ruff")
    session.run("ruff", "check", "src", "eval", "tests")
    session.run("ruff", "format", "--check", "src", "eval", "tests")


@nox.session
def tests(session: nox.Session) -> None:
    session.install("-r", "requirements-dev.txt")
    session.run("pytest", "-q", "--timeout=120")


@nox.session
def deptry(session: nox.Session) -> None:
    session.install("deptry")
    session.run("deptry", ".")


@nox.session
def semgrep(session: nox.Session) -> None:
    session.install("semgrep")
    session.run("semgrep", "--config", ".semgrep.yml", "--error", "src")


@nox.session
def schemathesis(session: nox.Session) -> None:
    session.install("-r", "requirements-dev.txt")
    session.run("python", "scripts/export_openapi.py", "--output", "docs/api/control_api_openapi.json")
    session.run("python", "scripts/run_schemathesis_ci.py", "--output-dir", "security_reports", "--max-examples", "10")


@nox.session
def coverage_diff(session: nox.Session) -> None:
    session.install("diff-cover")
    session.run("diff-cover", "coverage.xml", "--compare-branch", "origin/main")
