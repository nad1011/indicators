"""Exact-byte offline reference freezer; never invokes strategy/account runners."""

import ast
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path


def _dependencies(workspace, seeds):
    roots = [workspace / name for name in ("src", "scripts", "tests")]
    pending, found = list(seeds), set()
    while pending:
        path = pending.pop()
        if path in found or not path.is_file():
            continue
        found.add(path)
        if path.suffix != ".py":
            continue
        for node in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                prefix = node.module or ""
                if node.level:
                    base = path.parent
                    for _ in range(node.level - 1):
                        base = base.parent
                    candidates = [base / prefix.replace(".", "/")]
                else:
                    candidates = [root / prefix.replace(".", "/") for root in roots]
                for candidate in candidates:
                    pending.extend([candidate.with_suffix(".py"), candidate / "__init__.py"])
                    pending.extend(candidate / (alias.name + ".py") for alias in node.names)
            for name in names:
                for root in roots:
                    candidate = root / name.replace(".", "/")
                    pending.extend([candidate.with_suffix(".py"), candidate / "__init__.py"])
    return found


def freeze_reference(workspace: Path, output: Path) -> dict:
    workspace, output = Path(workspace).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    seeds = set((workspace / "src/az03_mt5").rglob("*"))
    seeds = {path for path in seeds if path.is_file() and "__pycache__" not in path.parts}
    seeds.update((workspace / "tests").glob("test_az03_mt5*"))
    seeds.update(path for path in (workspace / "scripts").glob("*az03*")
                 if "native" not in path.name)
    seeds = {path for path in seeds if path.is_file()}
    files = _dependencies(workspace, seeds)
    # Import in a fresh interpreter so already-cached modules cannot hide loaded bytes.
    trace = """
import importlib, json, pathlib, sys
workspace = pathlib.Path(sys.argv[1]).resolve()
sys.path[:0] = [str(workspace / p) for p in ('src', 'scripts', 'tests')]
importlib.import_module('az03_mt5.strategy')
print(json.dumps(sorted({str(pathlib.Path(m.__file__).resolve().relative_to(workspace))
 for m in list(sys.modules.values()) if getattr(m, '__file__', None)
 and pathlib.Path(m.__file__).resolve().is_relative_to(workspace)
 and pathlib.Path(m.__file__).suffix == '.py'})))
"""
    loaded = json.loads(subprocess.run(
        [sys.executable, "-B", "-c", trace, str(workspace)], cwd=workspace,
        check=True, text=True, capture_output=True,
    ).stdout)
    files.update(workspace / name for name in loaded)
    manifest = {
        "git_head": subprocess.run(
            ["git", "-C", str(workspace), "rev-parse", "HEAD"], check=True,
            text=True, capture_output=True,
        ).stdout.strip(),
        "python_version": platform.python_version(),
        "loaded_project_files": [Path(name).as_posix() for name in loaded],
        "fixtures": sorted(path.relative_to(workspace).as_posix() for path in seeds
                           if path.parent == workspace / "tests"),
        "files": {},
    }
    for path in sorted(files):
        relative = path.relative_to(workspace).as_posix()
        payload = path.read_bytes()
        destination = output / "bytes" / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(payload)
        manifest["files"][relative] = {"sha256": hashlib.sha256(payload).hexdigest(),
                                       "size": len(payload)}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
