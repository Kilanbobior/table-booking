"""Retriever: query → embedding → поиск top-K (dense / BM25 / гибрид через Reciprocal Rank Fusion)."""
from __future__ import annotations

from dataclasses import dataclass, field

from src.retrieval.bm25 import BM25Index
from src.retrieval.index import ChunkIndex


@dataclass
class Hit:
    idx: int
    chunk: dict
    score: float                    # cosine для dense, BM25 для bm25, RRF для hybrid
    dense: float | None = None      # cosine (нужен порогу фильтра даже в гибриде)
    rerank: float | None = None
    trace: list = field(default_factory=list)


class Retriever:
    def __init__(self, cfg: dict, index: ChunkIndex | None = None):
        self.cfg = cfg
        self.index = index or ChunkIndex(cfg)
        self.mode = cfg["retrieval"]["mode"]
        self.bm25 = None
        if self.mode in ("bm25", "hybrid"):
            self.bm25 = BM25Index([c["text"] for c in self.index.chunks], cfg["preprocessing"]["lang"])

    def _dense(self, query: str, k: int):
        q = self.index.encoder.encode_queries([query])[0]
        res = self.index.search(q, k)
        if not res:
            raise RuntimeError(f"векторный поиск вернул 0 результатов — индекс {self.index.collection} пуст")
        return res, q

    def retrieve(self, query: str, k: int | None = None) -> list[Hit]:
        k = k or self.cfg["retrieval"]["top_k"]
        chunks = self.index.chunks
        if self.mode == "dense":
            res, _ = self._dense(query, k)
            return [Hit(i, chunks[i], s, dense=s) for i, s in res]
        if self.mode == "bm25":
            return [Hit(i, chunks[i], s) for i, s in self.bm25.search(query, k)]
        # hybrid: RRF(rank) = Σ w / (60 + rank) — устойчиво к разным шкалам score
        alpha = self.cfg["retrieval"].get("hybrid_alpha", 0.5)
        dense, q = self._dense(query, k * 2)
        lex = self.bm25.search(query, k * 2)
        fused: dict[int, float] = {}
        for w, res in ((alpha, dense), (1 - alpha, lex)):
            for rank, (i, _) in enumerate(res):
                fused[i] = fused.get(i, 0.0) + w / (60 + rank + 1)
        top = sorted(fused.items(), key=lambda x: -x[1])[:k]
        cos = dict(dense)
        out = []
        for i, s in top:
            d = cos.get(i)
            if d is None:
                d = float(self.index.vectors[i] @ q)
            out.append(Hit(i, chunks[i], s, dense=d))
        return out
