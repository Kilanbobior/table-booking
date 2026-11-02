"""Метрики качества.

Релевантность фрагмента задаётся «доказательствами» (evidence): короткими дословными фразами из книги,
в которых лежит ответ. Фрагмент релевантен, если содержит хотя бы одну такую фразу. Это строже, чем «нужный
рассказ»: рассказ — 5–10 тыс. слов, и попасть в него легко, а найти нужное место — нет.
Если у вопроса нет evidence, релевантность считается по единице текста (глава/рассказ).

Поиск:
  Hit@K        — среди первых K фрагментов есть релевантный;
  Recall@K     — доля фраз-доказательств, покрытых первыми K фрагментами (вопросы, где ответ в 2 местах);
  Precision@K  — доля релевантных среди первых K;
  MRR          — 1 / позиция первого релевантного;
  StoryHit@K   — среди первых K есть хотя бы фрагмент нужного произведения (грубая, «лёгкая» метрика).
Генерация:
  FactCov      — доля ключевых фактов эталона, найденных в ответе (имена, числа, места);
  Refusal      — отказ на вопросах «нет в книгах» (хорошо) и ложные отказы (плохо);
  CitePrec     — доля процитированных [n] фрагментов, которые релевантны;
  Judge        — оценка LLM-судьи: faithfulness и correctness, 1–5.
"""
from __future__ import annotations

import re
import statistics as st


def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("_", "")
    return re.sub(r"\s+", " ", s).strip()


def _evidence_hits(chunk: dict, evidence: list[str]) -> set[int]:
    body = chunk.get("_norm") or norm(chunk["body"])
    return {i for i, e in enumerate(evidence) if norm(e) in body}


def relevant(chunk: dict, q: dict) -> bool:
    if q.get("evidence"):
        return bool(_evidence_hits(chunk, q["evidence"]))
    return bool(set(chunk["units"]) & set(q.get("units", [])))


def retrieval_metrics(ranked: list[dict], q: dict, ks=(1, 3, 5, 10, 20)) -> dict:
    rel = [relevant(c, q) for c in ranked]
    ev = q.get("evidence") or []
    out = {}
    for k in ks:
        top = ranked[:k]
        out[f"hit@{k}"] = float(any(rel[:k]))
        out[f"precision@{k}"] = sum(rel[:k]) / k
        if ev:
            covered = set().union(*[_evidence_hits(c, ev) for c in top]) if top else set()
            out[f"recall@{k}"] = len(covered) / len(ev)
        else:
            out[f"recall@{k}"] = out[f"hit@{k}"]
        out[f"story_hit@{k}"] = float(any(set(c["stories"]) & set(q.get("stories", [])) for c in top))
    first = next((i for i, r in enumerate(rel) if r), None)
    out["mrr"] = 0.0 if first is None else 1.0 / (first + 1)
    return out


def fact_coverage(answer: str, facts: list[str]) -> float:
    if not facts:
        return float("nan")
    a = norm(answer)
    return sum(any(norm(alt) in a for alt in f.split("|")) for f in facts) / len(facts)


def mean(xs) -> float:
    xs = [x for x in xs if x == x]
    return st.fmean(xs) if xs else float("nan")


def aggregate(rows: list[dict], keys: list[str]) -> dict:
    return {k: mean(r[k] for r in rows if k in r) for k in keys}


def bootstrap_ci(xs: list[float], n: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% доверительный интервал среднего — чтобы не делать выводов из разницы в 0.01 на 50 вопросах."""
    import random
    xs = [x for x in xs if x == x]
    if not xs:
        return float("nan"), float("nan")
    rnd = random.Random(seed)
    means = sorted(st.fmean(rnd.choices(xs, k=len(xs))) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]
