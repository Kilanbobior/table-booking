"""Полный конвейер: вопрос → retriever (top-K) → фильтры → reranker (top-N) → LLM → ответ + источники.

Защита от галлюцинаций — в три слоя:
  1) если после фильтров контекст пуст (порог cosine/reranker'а, если задан), LLM не вызывается → отказ;
  2) strict-промпт: только по контексту, ссылки [n], фиксированная фраза отказа;
  3) пост-проверка ответа: распознаём отказ (тогда источники не показываем), показываем только процитированные
     фрагменты; если модель не поставила ни одной ссылки — показываем все переданные ей фрагменты с пометкой.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from src.filtering.filters import apply_filters
from src.generation.llm import LLM, cited, is_refusal
from src.generation.prompts import REFUSAL, build_messages, lang_of
from src.retrieval.retriever import Hit, Retriever


@dataclass
class RAGResult:
    question: str
    answer: str
    sources: list[dict]
    refused: bool
    retrieved: list[Hit] = field(default_factory=list)
    filtered: list[Hit] = field(default_factory=list)
    dropped: list[dict] = field(default_factory=list)
    context: list[Hit] = field(default_factory=list)
    timings: dict = field(default_factory=dict)
    cited_ok: bool = True


class RAGPipeline:
    def __init__(self, cfg: dict, retriever: Retriever | None = None, llm: LLM | None = None):
        self.cfg = cfg
        self.retriever = retriever or Retriever(cfg)
        self.reranker = None
        self._reranker_ru = None
        if cfg["reranker"]["enabled"]:
            from src.reranking.reranker import Reranker
            self.reranker = Reranker(cfg)
        self.llm = llm
        if self.llm is None and cfg["generation"]["backend"] != "extractive":
            self.llm = LLM(cfg)
            self.llm.check()

    def retrieve_context(self, question: str) -> tuple[list[Hit], list[Hit], list[dict], list[Hit], dict]:
        t0 = time.perf_counter()
        hits = self.retriever.retrieve(question)
        t1 = time.perf_counter()
        kept, dropped = apply_filters(hits, self.cfg)
        top_n = self.cfg["reranker"].get("top_n", 5)
        rr = self.reranker
        if rr is not None and lang_of(question) == "ru" and self.cfg["reranker"].get("model_ru"):
            if self._reranker_ru is None:                       # загружаем только при первом русском вопросе
                from src.reranking.reranker import Reranker
                self._reranker_ru = Reranker(self.cfg, self.cfg["reranker"]["model_ru"])
            rr = self._reranker_ru
        if rr is not None:
            ctx = rr.rerank(question, list(kept), top_n, self.cfg["reranker"].get("min_score"))
        else:
            ctx = kept[:top_n]
        t2 = time.perf_counter()
        return hits, kept, dropped, ctx, {"retrieve_s": t1 - t0, "filter_rerank_s": t2 - t1}

    def answer(self, question: str) -> RAGResult:
        hits, kept, dropped, ctx, tm = self.retrieve_context(question)
        res = RAGResult(question, "", [], False, hits, kept, dropped, ctx, tm)
        if not ctx:                                           # слой 1: нечего дать модели
            res.answer, res.refused = REFUSAL[lang_of(question)], True
            return res
        t = time.perf_counter()
        if self.llm is None:                                  # extractive-режим
            res.answer = ctx[0].chunk["body"]
            nums = [1]
        else:
            res.answer = self.llm.chat(build_messages(question, ctx, self.cfg["generation"].get("prompt", "strict")))
            nums = cited(res.answer, len(ctx))
        res.timings["generate_s"] = time.perf_counter() - t
        if is_refusal(res.answer):                            # слой 3: отказ → без источников
            res.refused = True
            return res
        if not nums:
            res.cited_ok = False
            nums = list(range(1, len(ctx) + 1))
        for n in nums:
            c = ctx[n - 1].chunk
            res.sources.append({"n": n, "title": c["title"], "section": c["section"], "url": c.get("url"),
                                "chunk_id": c["chunk_id"]})
        return res


def format_answer(res: RAGResult, debug: bool = False) -> str:
    lines = []
    if debug:
        lines.append(f"── retriever: {len(res.retrieved)} кандидатов, после фильтров {len(res.filtered)}, "
                     f"в контекст {len(res.context)}  ({', '.join(f'{k}={v:.2f}' for k, v in res.timings.items())})")
        for h in res.retrieved[:10]:
            lines.append(f"   cos={h.dense if h.dense is not None else float('nan'):.3f}  {' › '.join(h.chunk['section'])[:90]}")
        for d in res.dropped[:10]:
            lines.append(f"   ✗ {d['chunk_id']}: {d['reason']}")
        for n, h in enumerate(res.context, 1):
            rr = f"rerank={h.rerank:.3f}" if h.rerank is not None else ""
            lines.append(f"   [{n}] {rr} {' › '.join(h.chunk['section'])[:90]}")
        lines.append("")
    lines.append("Ответ:")
    lines.append(res.answer)
    if res.sources:
        lines.append("")
        lines.append("Источники:" + ("" if res.cited_ok else " (модель не поставила ссылки — показан весь контекст)"))
        for s in res.sources:
            lines.append(f"- [{s['n']}] {' › '.join(s['section'])} — {s['url']}")
    return "\n".join(lines)
