import ast
import os
from pathlib import Path

ROOT = Path(".")
IGNORE_DIRS = {
    ".venv",
    "venv",
    ".git",
    "node_modules",
    "__pycache__",
    "backups",
    "dist",
    "build",
    ".pytest_cache",
    ".mypy_cache",
    "coverage",
    "htmlcov",
    "VO3LK3R_EVALPACK_workflows_v2",
    "VO3LK3R_EVALPACK_workflows_v2_1",
    "src.vo3lkr_automation.egg-info",
}
IGNORE_IMPORTS = {
    "typing",
    "pathlib",
    "dataclasses",
    "json",
    "re",
    "os",
    "sys",
    "time",
    "uuid",
    "logging",
    "datetime",
    "collections",
    "subprocess",
    "shutil",
    "abc",
    "enum",
    "contextvars",
    "contextlib",
    "threading",
    "traceback",
    "functools",
    "inspect",
    "importlib",
    "types",
    "signal",
    "platform",
    "socket",
    "math",
    "random",
    "hashlib",
    "tempfile",
    "io",
    "multiprocessing",
    "concurrent",
    "asyncio",
    "glob",
    "shlex",
    "warnings",
    "urllib",
    "email",
    "textwrap",
    "copy",
    "csv",
    "site",
    "weakref",
    "operator",
    "itertools",
    "fnmatch",
    "pickle",
    "statistics",
    "unittest",
    "doctest",
    "pdb",
    "difflib",
    "argparse",
    "optparse",
    "getpass",
    "tty",
    "termios",
    "fcntl",
    "resource",
    "grp",
    "pwd",
    "syslog",
    "mmap",
    "select",
    "selectors",
    "asyncore",
    "asynchat",
    "ssl",
    "ftplib",
    "poplib",
    "imaplib",
    "nntplib",
    "smtplib",
    "smtpd",
    "telnetlib",
    "socketserver",
    "http",
    "xml",
    "html",
    "cgi",
    "cgitb",
    "wsgiref",
    "xmlrpc",
    "turtle",
    "cmd",
    "tkinter",
    "pydoc",
    "distutils",
    "ensurepip",
    "venv",
    "zipfile",
    "tarfile",
    "gzip",
    "bz2",
    "lzma",
    "zlib",
    "binascii",
    "struct",
    "codecs",
    "unicodedata",
    "string",
    "locale",
    "gettext",
    "decimal",
    "fractions",
    "numbers",
    "bisect",
    "heapq",
    "array",
    "sched",
    "queue",
    "pprint",
    "reprlib",
    "graphlib",
    "zoneinfo",
    "setuptools",
}

imports = set()

print(f"Scanning {ROOT.absolute()}...")

for root, dirs, files in os.walk(ROOT):
    # Modify dirs in-place to skip ignored directories
    dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

    for file in files:
        if file.endswith(".py"):
            path = Path(root) / file
            try:
                content = path.read_text(encoding="utf-8")
                tree = ast.parse(content)
            except Exception:
                # print(f"Error parsing {path}: {e}")
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for n in node.names:
                        imports.add(n.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module.split(".")[0])

# Filter out local modules (heuristic)
local_modules = {"src", "dashboard", "eval", "tests", "tools", "vo3lkr_template_pdf"}
third_party = sorted(i for i in imports if i not in IGNORE_IMPORTS and i not in local_modules)

print("\nDetected 3rd Party Imports:")
for lib in third_party:
    print(f"- {lib}")
