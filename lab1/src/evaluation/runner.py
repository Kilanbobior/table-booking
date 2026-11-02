"""Прогон набора вопросов через полный конвейер и запись результатов (python cli.py eval)."""
from __future__ import annotations

import time

from src.common import get_logger, path, read_jsonl, write_jsonl
from src.evaluation.metrics import aggregate, fact_coverage, relevant, retrieval_metrics
from src.generation.prompts import build_context

log = get_logger("eval")


def load_questions(cfg: dict) -> list[dict]:
    return read_jsonl(path(cfg["evaluation"]["questions"]))


def evaluate_pipeline(cfg: dict, name: str = "pipeline_eval", judge: bool = False, limit: int | None = None,
                      pipe=None, questions=None, lang: str = "en") -> tuple[list[dict], dict]:
    """lang: на каком языке задавать вопросы (en — как текст книг; ru — кросс-языковой режим)."""
    from src.pipeline import RAGPipeline
    pipe = pipe or RAGPipeline(cfg)
    questions = questions or load_questions(cfg)
    if limit:
        questions = questions[:limit]
    j = None
    if judge:
        from src.evaluation.judge import Judge
        j = Judge(cfg)
    rows = []
    for i, q in enumerate(questions, 1):
        t = time.perf_counter()
        question = q["question_ru"] if lang == "ru" else q["question"]
        res = pipe.answer(question)
        dt = time.perf_counter() - t
        ctx = [h.chunk for h in res.context]
        row = {"id": q["id"], "type": q["type"], "question": question, "expected": q["answer"],
               "answer": res.answer, "refused": res.refused, "latency_s": dt,
               "context": [c["chunk_id"] for c in ctx], "sources": [s["title"] for s in res.sources]}
        if q["type"] == "unanswerable":
            row["refusal_ok"] = float(res.refused)
        else:
            row["false_refusal"] = float(res.refused)
            row["fact_cov"] = 0.0 if res.refused else fact_coverage(res.answer, q["facts"])
            row.update({f"ctx_{k}": v for k, v in retrieval_metrics(ctx, q, ks=(5,)).items()})
            if res.sources and not res.refused:
                rel = [relevant(next(c for c in ctx if c["chunk_id"] == s["chunk_id"]), q)
                       for s in res.sources]
                row["cite_precision"] = sum(rel) / len(rel)
                row["cited"] = float(res.cited_ok)
        if j is not None:
            row.update(j.score(question, q["answer"], build_context(res.context), res.answer))
        rows.append(row)
        log.info("[%d/%d] %s %s → %s", i, len(questions), q["id"], q["type"],
                 "ОТКАЗ" if res.refused else res.answer[:70].replace("\n", " "))
    keys = ["fact_cov", "false_refusal", "refusal_ok", "cite_precision", "cited", "ctx_hit@5", "ctx_recall@5",
            "faithfulness", "correctness", "latency_s"]
    summary = aggregate(rows, keys)
    out = path(cfg["evaluation"]["results_dir"])
    write_jsonl(out / f"{name}_answers.jsonl", rows)
    _write_md(out / f"{name}.md", name, rows, summary)
    log.info("итог: %s", {k: round(v, 3) for k, v in summary.items() if v == v})
    return rows, summary


def _write_md(p, name, rows, summary):
    lines = [f"# {name}", "", "| Метрика | Значение |", "|---|---|"]
    lines += [f"| {k} | {v:.3f} |" for k, v in summary.items() if v == v]
    lines += ["", "## По типам вопросов", "", "| Тип | n | FactCov | Отказы | Correctness |", "|---|---|---|---|---|"]
    for t in ("factoid", "lookup", "procedural", "context", "unanswerable"):
        rs = [r for r in rows if r["type"] == t]
        if not rs:
            continue
        a = aggregate(rs, ["fact_cov", "correctness"])
        refused = sum(r["refused"] for r in rs)
        lines.append(f"| {t} | {len(rs)} | {a['fact_cov']:.2f} | {refused}/{len(rs)} | {a['correctness']:.2f} |")
    lines += ["", "## Ответы", ""]
    for r in rows:
        lines.append(f"**{r['id']} ({r['type']}) {r['question']}**  ")
        lines.append(f"Эталон: {r['expected']}  ")
        lines.append(f"Ответ: {r['answer'][:600]}  ")
        if r.get("correctness") == r.get("correctness") and "correctness" in r:
            lines.append(f"Судья: faithfulness={r['faithfulness']}, correctness={r['correctness']} — {r['judge_comment']}  ")
        lines.append("")
    p.write_text("\n".join(lines), encoding="utf-8")
