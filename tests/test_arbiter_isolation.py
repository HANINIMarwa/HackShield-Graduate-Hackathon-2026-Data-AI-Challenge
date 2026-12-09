"""Guard rail: the arbiter must only see the EvidenceStore.

Statically checks arbiter.py: no import of vericlaim.extractors, no file-access
modules, no open() calls.
"""
import ast
import subprocess
import sys
from pathlib import Path

ARBITER = Path(__file__).resolve().parents[1] / "src" / "vericlaim" / "arbiter.py"
FORBIDDEN_MODULES = ("vericlaim.extractors", "extractors", "pathlib", "os", "io", "shutil", "glob")


def _imported_modules(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            # relative imports like "from .extractors import x" or "from . import extractors"
            yield node.module or ""
            for alias in node.names:
                yield f"{node.module or ''}.{alias.name}".lstrip(".")


def test_arbiter_does_not_import_extractors_or_file_modules():
    tree = ast.parse(ARBITER.read_text(encoding="utf-8"))
    for name in _imported_modules(tree):
        for bad in FORBIDDEN_MODULES:
            assert name != bad and not name.startswith(bad + "."), f"arbiter imports {name}"


def test_arbiter_does_not_call_open():
    tree = ast.parse(ARBITER.read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    assert not any(c.func.id == "open" for c in calls), "arbiter calls open()"


def test_arbiter_loads_no_extractor_or_pipeline_module_at_runtime():
    """Transitive check: importing the arbiter must not load any module that reads claim files."""
    code = (f"import sys; sys.path.insert(0, {str(ARBITER.parents[1])!r})\n"
            "import vericlaim.arbiter\n"
            "bad = [m for m in sys.modules if m.startswith('vericlaim.') and "
            "m.split('.')[1] in ('extractors', 'validation', 'pipeline', 'cli', 'cases', 'review_store')]\n"
            "print(bad)\nsys.exit(1 if bad else 0)\n")
    done = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
