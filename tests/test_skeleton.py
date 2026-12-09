"""Smoke test: every skeleton module can be imported."""
import importlib

import pytest

MODULES = [
    "vericlaim",
    "vericlaim.models",
    "vericlaim.validation",
    "vericlaim.extractors",
    "vericlaim.extractors.form",
    "vericlaim.extractors.estimate",
    "vericlaim.evidence_store",
    "vericlaim.contract_rag",
    "vericlaim.consistency",
    "vericlaim.fraud",
    "vericlaim.arbiter",
    "vericlaim.pipeline",
    "vericlaim.cli",
]


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name):
    importlib.import_module(name)
