"""Blind arbiter: produces the decision from the EvidenceStore ONLY.

Rule: this module must never import from vericlaim.extractors and never read raw
files (no open(), pathlib, file paths). Enforced by tests/test_arbiter_isolation.py.
"""
