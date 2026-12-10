"""Dense clause retrieval and hybrid fusion (D47): multilingual-e5-small through onnxruntime, merged with BM25.

No new dependency: `onnxruntime`, `tokenizers` and `huggingface_hub` already come with faster-whisper. The model
(`intfloat/multilingual-e5-small`, MIT licence, ONNX export) is downloaded once into the Hugging Face cache and then
runs locally on CPU; nothing is sent anywhere. Embeddings are mean-pooled and L2-normalised as the model card says
(`query: ` and `passage: ` prefixes). Hybrid = reciprocal rank fusion of the BM25 ranking and the dense ranking
(Cormack et al. 2009, k = 60). Like BM25, this is a measured side-check: the rules still choose the cited clauses.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

import numpy as np

from vericlaim.contract_rag import Clause, ClauseRetriever, clause_evidence
from vericlaim.models import Evidence

REPO = "intfloat/multilingual-e5-small"
RRF_K = 60
MAX_TOKENS = 256


@lru_cache(maxsize=1)
def _encoder():
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    model = hf_hub_download(REPO, "onnx/model.onnx")
    tokenizer = Tokenizer.from_file(hf_hub_download(REPO, "onnx/tokenizer.json"))
    tokenizer.enable_truncation(MAX_TOKENS)
    tokenizer.enable_padding()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    return ort.InferenceSession(model, options, providers=["CPUExecutionProvider"]), tokenizer


def embed(texts: list[str], prefix: str) -> np.ndarray:
    """Unit-length embeddings of `texts`, `prefix` being "query: " or "passage: "."""
    session, tokenizer = _encoder()
    encoded = tokenizer.encode_batch([prefix + t for t in texts])
    ids = np.array([e.ids for e in encoded], dtype=np.int64)
    mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
    inputs = {"input_ids": ids, "attention_mask": mask}
    if any(i.name == "token_type_ids" for i in session.get_inputs()):
        inputs["token_type_ids"] = np.zeros_like(ids)
    hidden = session.run(None, inputs)[0]
    pooled = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
    return pooled / np.linalg.norm(pooled, axis=1, keepdims=True)


class HybridRetriever:
    """BM25 and multilingual-e5-small, merged with reciprocal rank fusion."""

    def __init__(self, clauses: list[Clause]):
        self._clauses = clauses
        self._bm25 = ClauseRetriever(clauses)
        self._vectors = embed([f"{c.title}. {c.text}" for c in clauses], "passage: ")

    def dense_ranking(self, query: str) -> list[int]:
        """Clause indexes, best first, by cosine similarity with the query."""
        scores = self._vectors @ embed([query], "query: ")[0]
        return [int(i) for i in np.argsort(-scores, kind="stable")]

    def bm25_ranking(self, query: str) -> list[int]:
        """Clause indexes with a positive BM25 score, best first."""
        order = [e.attributes["clause_id"] for e in self._bm25.retrieve(query, k=len(self._clauses))]
        return [next(i for i, c in enumerate(self._clauses) if c.clause_id == cid) for cid in order]

    def retrieve(self, query: str, k: int = 2) -> list[Evidence]:
        """Top-k clauses by fused rank; confidence = fused score divided by the best fused score."""
        if not query.strip():
            return []
        fused: dict[int, float] = {}
        for ranking in (self.bm25_ranking(query), self.dense_ranking(query)):
            for rank, index in enumerate(ranking):
                fused[index] = fused.get(index, 0.0) + 1.0 / (RRF_K + rank + 1)
        ranked = sorted(fused.items(), key=lambda p: p[1], reverse=True)[:k]
        best = ranked[0][1]
        return [clause_evidence(self._clauses[i], "hybrid", round(score / best, 4)) for i, score in ranked]
