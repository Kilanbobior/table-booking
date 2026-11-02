"""Cross-encoder reranker: читает пару (вопрос, фрагмент) целиком и заново сортирует кандидатов."""
from __future__ import annotations

from src.common import get_logger
from src.retrieval.retriever import Hit

log = get_logger("reranker")
_MODELS: dict[str, object] = {}


class Reranker:
    def __init__(self, cfg: dict, key: str | None = None):
        self.key = key or cfg["reranker"]["model"]
        spec = cfg["models"]["rerankers"][self.key]
        if self.key not in _MODELS:
            from sentence_transformers import CrossEncoder
            import torch
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            _MODELS[self.key] = CrossEncoder(spec["name"], max_length=spec.get("max_length", 512), device=dev)
            log.info("reranker: %s (%s)", spec["name"], dev)
        self.model = _MODELS[self.key]

    def rerank(self, query: str, hits: list[Hit], top_n: int, min_score: float | None = None) -> list[Hit]:
        if not hits:
            return []
        scores = self.model.predict([(query, h.chunk["text"]) for h in hits], batch_size=16,
                                    show_progress_bar=False)
        for h, s in zip(hits, scores):
            h.rerank = float(s)
        out = sorted(hits, key=lambda h: -h.rerank)
        if min_score is not None:
            out = [h for h in out if h.rerank >= min_score]
        return out[:top_n]
