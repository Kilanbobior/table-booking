"""Фильтрация контекста между retriever'ом и reranker'ом.

  similarity threshold  — отсекаем кандидатов с cosine < min_score
  min_words             — слишком короткие фрагменты
  metadata              — фильтр по метаданным (например, только одна книга: {"book": "1661"})
  dedup                 — почти одинаковые фрагменты (Жаккар по словам ≥ порога; актуально для overlap)
  max_per_unit          — не больше N фрагментов одной главы/рассказа (разнообразие контекста)
  max_docs              — общий лимит кандидатов
"""
from __future__ import annotations

import re

from src.retrieval.retriever import Hit

_W = re.compile(r"\w+", re.UNICODE)


def _jaccard(a: str, b: str) -> float:
    sa, sb = set(_W.findall(a.lower())), set(_W.findall(b.lower()))
    return len(sa & sb) / max(1, len(sa | sb))


def apply_filters(hits: list[Hit], cfg: dict, metadata: dict | None = None) -> tuple[list[Hit], list[dict]]:
    f = cfg["filters"]
    if not f.get("enabled", True):
        return hits, []
    kept: list[Hit] = []
    dropped: list[dict] = []
    per_unit: dict[str, int] = {}
    for h in hits:
        c = h.chunk
        reason = None
        if f.get("min_score") is not None and h.dense is not None and h.dense < f["min_score"]:
            reason = f"score {h.dense:.3f} < {f['min_score']}"
        elif c["n_words"] < f.get("min_words", 0):
            reason = f"{c['n_words']} слов < {f['min_words']}"
        elif metadata and any(str(c.get(k)) != str(v) for k, v in metadata.items()):
            reason = "фильтр метаданных"
        elif any(_jaccard(c["body"], k.chunk["body"]) >= f.get("dedup_threshold", 1.01) for k in kept):
            reason = "дубликат"
        elif f.get("max_per_unit") and all(per_unit.get(u, 0) >= f["max_per_unit"] for u in c["units"]):
            reason = f"> {f['max_per_unit']} фрагм. одной главы"
        elif len(kept) >= f.get("max_docs", 10 ** 9):
            reason = "лимит max_docs"
        if reason:
            dropped.append({"chunk_id": c["chunk_id"], "reason": reason})
            continue
        for u in c["units"]:
            per_unit[u] = per_unit.get(u, 0) + 1
        kept.append(h)
    return kept, dropped
