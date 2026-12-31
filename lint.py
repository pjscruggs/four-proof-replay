"""Check every replay source, including tests, private helpers and the report script."""

import ast
from collections.abc import Iterator
from pathlib import Path
import subprocess
import sys
import tomllib

import lizard

ROOT = Path(__file__).resolve().parent
"""Start discovery here so a caller's current directory cannot change coverage."""

CONFIG = ROOT / "ruff.toml"
"""Shared Ruff and Lizard complexity policy."""

LIMIT = tomllib.loads(CONFIG.read_text("utf8"))["lint"]["mccabe"]["max-complexity"]
"""Largest permitted cyclomatic complexity, inclusive."""

SOURCE_TYPES = {".py", ".pyi", ".cpp", ".cc", ".cxx", ".c", ".h", ".hpp", ".js", ".mjs"}
"""Source extensions covered by the replay's Python, native and browser checks."""


def sources(directory: Path) -> Iterator[Path]:
    """Walk the project without consulting ignore files or descending into installed environments."""
    for path in sorted(directory.iterdir()):
        if path.is_dir():
            if path.name != ".git" and not (path / "pyvenv.cfg").exists():
                yield from sources(path)
        elif path.suffix.lower() in SOURCE_TYPES:
            yield path


def check_functions(path: Path, text: str) -> Iterator[str]:
    """Check each function's complexity and the documentation on native and JS definitions."""
    # Lizard consumes its suppression directives while parsing, before returning the functions.
    source = text.replace("#lizard forgive", "#disabled directive")
    result = lizard.analyze_file.analyze_source_code(str(path), source)
    lines = text.splitlines()
    for function in result.function_list:
        score = function.cyclomatic_complexity
        if score > LIMIT:
            yield f"{path}:{function.start_line}: {function.name} has complexity {score} > {LIMIT}"
        if path.suffix.lower() not in {".py", ".pyi"}:
            before = lines[function.start_line - 2].strip() if function.start_line > 1 else ""
            if not (before.startswith("///") or before.endswith("*/")):
                yield f"{path}:{function.start_line}: missing documentation for {function.name}"


def attribute_name(node: ast.stmt, instance: bool) -> str | None:
    """Recognize named module or class attributes and fields assigned by a constructor."""
    if isinstance(node, ast.AnnAssign):
        target = node.target
    elif isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
    else:
        return None
    if not instance and isinstance(target, ast.Name):
        return target.id
    if instance and isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
        if target.value.id == "self":
            return target.attr
    return None


def attribute_docs(node) -> Iterator[tuple[int, str]]:
    """Find PEP 258 attributes without a nonempty string directly after the assignment."""
    instance = not isinstance(node, (ast.Module, ast.ClassDef))
    if instance and node.name != "__init__":
        return
    for i, statement in enumerate(node.body):
        name = attribute_name(statement, instance)
        if not name:
            continue
        following = node.body[i + 1 : i + 2]
        if not following or not isinstance(following[0], ast.Expr):
            yield statement.lineno, name
            continue
        value = following[0].value
        if (
            not isinstance(value, ast.Constant)
            or not isinstance(value.value, str)
            or not value.value.strip()
        ):
            yield statement.lineno, name


def documentation(path: Path, text: str) -> Iterator[str]:
    """Check actual Python docstrings, including definitions Ruff treats as private."""
    tree = ast.parse(text, filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if not (ast.get_docstring(node) or "").strip():
                name = getattr(node, "name", "module")
                yield f"{path}:{getattr(node, 'lineno', 1)}: missing docstring for {name}"
            for line, name in attribute_docs(node):
                yield f"{path}:{line}: missing attribute docstring for {name}"


def main() -> int:
    """Run both complexity measures and the docstring checks, failing on any finding."""
    files = list(sources(ROOT))
    python = [path for path in files if path.suffix.lower() in {".py", ".pyi"}]
    ruff = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--config", CONFIG, "--ignore-noqa", *python],
        cwd=ROOT,
    )
    errors = []
    for path in files:
        text = path.read_text("utf8")
        relative = path.relative_to(ROOT)
        errors.extend(check_functions(relative, text))
        if path in python:
            errors.extend(documentation(relative, text))
    for error in errors:
        print(error, file=sys.stderr)
    print(
        f"Checked {len(files)} sources with complexity limit {LIMIT} and {len(python)} Python modules for docstrings."
    )
    return int(bool(errors or ruff.returncode))


if __name__ == "__main__":
    raise SystemExit(main())
