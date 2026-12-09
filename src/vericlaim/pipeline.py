"""Deterministic orchestrator: runs validation -> extractors -> EvidenceStore -> RAG,
consistency, fraud -> blind arbiter, and handles error states and routing.

The control flow is plain code; no LLM decides which steps run.
"""
