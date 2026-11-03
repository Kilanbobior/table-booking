"""Эксперименты исследовательской части. Каждый пишет таблицу в experiments/results/<name>.md (+ .json).

  python -m experiments.run embeddings   --models e5-small,e5-base,bge-m3,bge-small-en,minilm-en
  python -m experiments.run chunking     --models e5-small
  python -m experiments.run hybrid | topk | filters
  python -m experiments.run reranker     --rerankers ms-marco-minilm,bge-reranker-base,bge-reranker-m3
  python -m experiments.run crosslingual --models e5-small,e5-base,bge-m3
  python -m experiments.run generation   --llms qwen2.5:7b,qwen2.5:3b,gemma3:4b --prompts strict,basic [--judge]

Общие опции: --set key=value (как в cli.py), --embedding e5-small (модель для всех экспериментов, кроме embeddings).
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np

from src.common import get_logger, load_config, parse_overrides, path, write_json
from src.evaluation.metrics import aggregate, bootstrap_ci, mean, relevant, retrieval_metrics
from src.evaluation.runner import evaluate_pipeline, load_questions
from src.filtering.filters import apply_filters
from src.retrieval.index import ChunkIndex
from src.retrieval.retriever import Retriever

log = get_logger("experiments")
RES = path("experiments/results")
K = (1, 3, 5, 10, 20)


def with_(cfg: dict, **kv) -> dict:
    """with_(cfg, **{"retrieval.top_k": 10}) — копия конфига с изменёнными ключами."""
    from src.common import deep_update
    upd: dict = {}
    for key, val in kv.items():
        node = upd
        parts = key.split(".")
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = val
    return deep_update(cfg, upd)


def save(name: str, header: list[str], rows: list[list], notes: str = "", data=None):
    RES.mkdir(parents=True, exist_ok=True)
    fmt = lambda v: f"{v:.3f}" if isinstance(v, float) else str(v)  # noqa: E731
    md = [f"# {name}", "", notes, "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    md += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows]
    (RES / f"{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    write_json(RES / f"{name}.json", {"header": header, "rows": rows, "data": data})
    print("\n".join(md))


def answerable(qs):
    return [q for q in qs if q["type"] != "unanswerable"]


def run_retrieval(cfg: dict, qs: list[dict], k: int = 20, lang: str = "en") -> tuple[list[dict], float]:
    """→ per-question метрики + время на запрос. lang=ru — задаём русскую версию вопроса."""
    r = Retriever(cfg)
    rows = []
    t = time.perf_counter()
    for q in qs:
        hits = r.retrieve(q["question_ru"] if lang == "ru" else q["question"], k)
        m = retrieval_metrics([h.chunk for h in hits], q, K)
        m["ctx_words@5"] = sum(h.chunk["n_words"] for h in hits[:5])
        m["id"], m["type"] = q["id"], q["type"]
        rows.append(m)
    return rows, (time.perf_counter() - t) / max(1, len(qs))


MAIN = ["hit@1", "hit@5", "recall@5", "mrr", "story_hit@5"]


def summarize(rows):
    a = aggregate(rows, MAIN + ["precision@5", "ctx_words@5", "recall@20"])
    lo, hi = bootstrap_ci([r["mrr"] for r in rows])
    return a, f"{lo:.2f}–{hi:.2f}"


# ------------------------------------------------------------------ chunking
CHUNKING = [
    ("fixed 100", {"strategy": "fixed", "size": 100}),
    ("fixed 200", {"strategy": "fixed", "size": 200}),
    ("fixed 400", {"strategy": "fixed", "size": 400}),
    ("overlap 200/50", {"strategy": "overlap", "size": 200, "overlap": 50}),
    ("overlap 400/100", {"strategy": "overlap", "size": 400, "overlap": 100}),
    ("paragraph ≥40", {"strategy": "paragraph", "min_words": 40, "add_heading": True}),
    ("structure ≤100", {"strategy": "structure", "max_words": 100, "add_heading": True}),
    ("structure ≤200", {"strategy": "structure", "max_words": 200, "add_heading": True}),
    ("structure ≤200 без заголовка", {"strategy": "structure", "max_words": 200, "add_heading": False}),
    ("structure ≤400", {"strategy": "structure", "max_words": 400, "add_heading": True}),
]


def exp_chunking(cfg, qs, args):
    out, data = [], {}
    for model in args.models.split(","):
        for name, ch in CHUNKING:
            c = with_(cfg, **{"embeddings.model": model, "retrieval.mode": "dense"})
            c["preprocessing"]["chunking"] = {**cfg["preprocessing"]["chunking"], **ch}
            rows, _ = run_retrieval(c, qs)
            n = len(ChunkIndex(c).chunks)
            a, ci = summarize(rows)
            out.append([model, name, n, a["hit@1"], a["hit@5"], a["recall@5"], a["mrr"], ci, a["story_hit@5"],
                        a["precision@5"], round(a["ctx_words@5"])])
            data[f"{model}|{name}"] = rows
    save("chunking", ["Модель", "Стратегия", "Чанков", "Hit@1", "Hit@5", "Recall@5", "MRR", "MRR 95% ДИ",
                      "StoryHit@5", "Prec@5", "Слов в top-5"], out,
         f"Dense-поиск, {len(qs)} вопросов с ответом. Релевантен фрагмент, содержащий фразу-доказательство; "
         "StoryHit — попали хотя бы в нужный рассказ/повесть.", data)


# ------------------------------------------------------------------ эмбеддинги + BM25 / hybrid
def exp_embeddings(cfg, qs, args):
    out, data = [], {}
    specs = cfg["models"]["embeddings"]
    for model in args.models.split(","):
        c = with_(cfg, **{"embeddings.model": model, "retrieval.mode": "dense"})
        t = time.perf_counter()
        ChunkIndex(c, rebuild=True)
        t_index = time.perf_counter() - t
        rows, t_q = run_retrieval(c, qs)
        a, ci = summarize(rows)
        sp = specs[model]
        out.append([model, sp.get("name", sp.get("path")), sp["dim"], sp.get("params", ""), ",".join(sp["languages"]),
                    a["hit@1"], a["hit@5"], a["recall@5"], a["mrr"], ci, round(t_index), round(t_q * 1000)])
        data[model] = rows
    base = args.embedding or args.models.split(",")[0]
    for mode in ("bm25", "hybrid"):
        c = with_(cfg, **{"embeddings.model": base, "retrieval.mode": mode})
        rows, t_q = run_retrieval(c, qs)
        a, ci = summarize(rows)
        label = "BM25 (Snowball)" if mode == "bm25" else f"hybrid RRF ({base} + BM25)"
        out.append([label, "—", "—", "—", "en", a["hit@1"], a["hit@5"], a["recall@5"], a["mrr"], ci, "—",
                    round(t_q * 1000)])
        data[mode] = rows
    save("embeddings", ["Модель", "Чекпойнт", "Dim", "Параметры", "Языки", "Hit@1", "Hit@5", "Recall@5", "MRR",
                        "MRR 95% ДИ", "Индексация, с", "Запрос, мс"], out,
         f"Chunking: {cfg['preprocessing']['chunking']['strategy']} ≤{cfg['preprocessing']['chunking']['max_words']}"
         " слов с заголовком; dense-поиск (BM25 и гибрид — две последние строки). Вопросы на английском.", data)


# ------------------------------------------------------------------ dense / BM25 / hybrid
def exp_hybrid(cfg, qs, args):
    model = args.embedding or cfg["embeddings"]["model"]
    out = []
    for name, ch in (("structure ≤100", {"strategy": "structure", "max_words": 100}),
                     ("structure ≤200", {"strategy": "structure", "max_words": 200}),
                     ("fixed 200", {"strategy": "fixed", "size": 200})):
        for mode, alpha in (("dense", None), ("bm25", None), ("hybrid", 0.3), ("hybrid", 0.5), ("hybrid", 0.7)):
            c = with_(cfg, **{"embeddings.model": model, "retrieval.mode": mode, "retrieval.hybrid_alpha": alpha or 0.5})
            c["preprocessing"]["chunking"] = {**cfg["preprocessing"]["chunking"], **ch}
            rows, _ = run_retrieval(c, qs)
            a, ci = summarize(rows)
            label = mode if alpha is None else f"hybrid α={alpha}"
            out.append([name, label, a["hit@1"], a["hit@5"], a["recall@5"], a["recall@20"], a["mrr"], ci])
    save("hybrid", ["Chunking", "Поиск", "Hit@1", "Hit@5", "Recall@5", "Recall@20", "MRR", "MRR 95% ДИ"], out,
         f"Модель {model}. Гибрид — Reciprocal Rank Fusion; α — вес dense-списка.")


# ------------------------------------------------------------------ top-K
def exp_topk(cfg, qs, args):
    c = with_(cfg, **{"embeddings.model": args.embedding or cfg["embeddings"]["model"]})
    rows, _ = run_retrieval(c, qs, k=20)
    r = Retriever(c)
    words = {k: [] for k in K}
    for q in qs:
        hits = r.retrieve(q["question"], 20)
        for k in K:
            words[k].append(sum(h.chunk["n_words"] for h in hits[:k]))
    out = []
    for k in K:
        a = aggregate(rows, [f"hit@{k}", f"recall@{k}", f"precision@{k}", f"story_hit@{k}"])
        out.append([k, a[f"hit@{k}"], a[f"recall@{k}"], a[f"precision@{k}"], a[f"story_hit@{k}"], round(mean(words[k]))])
    multi = [q["id"] for q in qs if len(q["evidence"]) > 1]
    save("topk", ["K", "Hit@K", "Recall@K", "Precision@K", "StoryHit@K", "Слов в контексте"], out,
         f"Модель {c['embeddings']['model']}, поиск {c['retrieval']['mode']}. "
         f"Вопросы с ≥2 фразами-доказательствами: {len(multi)}.")


# ------------------------------------------------------------------ фильтры: порог сходства
def exp_filters(cfg, qs_all, args):
    c = with_(cfg, **{"embeddings.model": args.embedding or cfg["embeddings"]["model"]})
    r = Retriever(c)
    res = {q["id"]: r.retrieve(q["question"], 20) for q in qs_all}
    top1 = {"answerable": [max(h.dense for h in res[q["id"]]) for q in qs_all if q["type"] != "unanswerable"],
            "unanswerable": [max(h.dense for h in res[q["id"]]) for q in qs_all if q["type"] == "unanswerable"]}
    lo_t = round(min(top1["answerable"] + top1["unanswerable"]) - 0.01, 2)
    hi_t = round(max(top1["answerable"]) + 0.01, 2)
    out = []
    for thr in [None] + [round(x, 3) for x in np.linspace(lo_t, hi_t, 9)]:
        cc = with_(c, **{"filters.min_score": thr})
        kept_rel, empty_ans, empty_un, n_ctx = [], [], [], []
        for q in qs_all:
            kept, _ = apply_filters(list(res[q["id"]]), cc)
            if q["type"] == "unanswerable":
                empty_un.append(float(not kept))
            else:
                empty_ans.append(float(not kept))
                kept_rel.append(float(any(relevant(h.chunk, q) for h in kept)))
                n_ctx.append(len(kept))
        out.append(["нет" if thr is None else thr, mean(kept_rel), mean(empty_ans), mean(empty_un), mean(n_ctx)])
    notes = ("Порог cosine после retriever'а (top-20), затем dedup и max_per_unit. «Релевантное осталось» — "
             "среди прошедших фильтр есть фрагмент с доказательством; «Отказ» — пустой контекст → LLM не вызывается.\n\n"
             f"Лучший cosine: вопросы с ответом min={min(top1['answerable']):.3f} "
             f"медиана={np.median(top1['answerable']):.3f}; без ответа min={min(top1['unanswerable']):.3f} "
             f"медиана={np.median(top1['unanswerable']):.3f} max={max(top1['unanswerable']):.3f}.")
    save("filters", ["Порог cosine", "Релевантное осталось", "Ложный отказ (есть ответ)",
                     "Верный отказ (нет ответа)", "Фрагментов после фильтра"], out, notes, top1)


# ------------------------------------------------------------------ reranker
def exp_reranker(cfg, qs_all, args):
    from src.reranking.reranker import Reranker
    c = with_(cfg, **{"embeddings.model": args.embedding or cfg["embeddings"]["model"], "filters.min_score": None})
    r = Retriever(c)
    qs = answerable(qs_all)
    cand = {q["id"]: apply_filters(r.retrieve(q["question"], 20), c)[0] for q in qs_all}
    out, data = [], {}

    def row(label, ranked_by_q, t_ms):
        rows = [retrieval_metrics([h.chunk for h in ranked_by_q[q["id"]]], q, (1, 3, 5)) for q in qs]
        a = aggregate(rows, ["hit@1", "hit@3", "mrr", "recall@5", "precision@5"])
        lo, hi = bootstrap_ci([x["mrr"] for x in rows])
        out.append([label, a["hit@1"], a["hit@3"], a["mrr"], f"{lo:.2f}–{hi:.2f}", a["recall@5"], a["precision@5"], t_ms])
        data[label] = rows

    row("без reranker'а (порядок retriever'а)", cand, 0)
    for key in args.rerankers.split(","):
        rr = Reranker(c, key)
        ranked, t = {}, time.perf_counter()
        for q in qs_all:
            ranked[q["id"]] = rr.rerank(q["question"], list(cand[q["id"]]), top_n=20)
        t_ms = round((time.perf_counter() - t) / len(qs_all) * 1000)
        row(f"+ {key}", ranked, t_ms)
        data[f"{key}_top1"] = {
            "answerable": [ranked[q["id"]][0].rerank for q in qs if ranked[q["id"]]],
            "unanswerable": [ranked[q["id"]][0].rerank for q in qs_all if q["type"] == "unanswerable" and ranked[q["id"]]]}
    lines = ["Кандидаты: top-20 retriever'а → dedup/max_per_unit (без порога), reranker пересортировывает их; "
             "метрики по первым 1/3/5. Время — на один вопрос (все кандидаты).", ""]
    for key in args.rerankers.split(","):
        d = data.get(f"{key}_top1")
        if d and d["unanswerable"]:
            lines.append(f"- {key}: top-1 score, с ответом — медиана {np.median(d['answerable']):.3f}, "
                         f"min {min(d['answerable']):.3f}; без ответа — медиана {np.median(d['unanswerable']):.3f}, "
                         f"max {max(d['unanswerable']):.3f}")
    save("reranker", ["Вариант", "Hit@1", "Hit@3", "MRR", "MRR 95% ДИ", "Recall@5", "Prec@5", "мс/вопрос"], out,
         "\n".join(lines), data)


# ------------------------------------------------------------------ LLM + промпты
def exp_generation(cfg, qs_all, args):
    from src.generation.llm import LLM
    from src.pipeline import RAGPipeline
    out = []
    base = RAGPipeline(with_(cfg, **{"generation.backend": "extractive"}))   # общий retriever/reranker
    llms = args.llms.split(",")
    runs = [(llms[0], p, "en") for p in args.prompts.split(",")]              # промпты сравниваем на основной LLM
    runs += [(m, "strict", "en") for m in llms[1:]]                            # модели — на strict-промпте
    runs.append((llms[0], "strict", "ru"))                                     # и русскими вопросами
    for model, prompt, lang in runs:
        c = with_(cfg, **{"generation.model": model, "generation.prompt": prompt})
        llm = LLM(c)
        llm.check()
        pipe = RAGPipeline.__new__(RAGPipeline)
        pipe.cfg, pipe.retriever, pipe.reranker, pipe.llm = c, base.retriever, base.reranker, llm
        pipe._reranker_ru = base._reranker_ru
        name = f"generation_{model.replace(':', '-')}_{prompt}_{lang}"
        _, s = evaluate_pipeline(c, name=name, judge=args.judge, pipe=pipe, questions=qs_all, lang=lang)
        base._reranker_ru = pipe._reranker_ru                      # переиспользуем загруженную модель
        out.append([model, prompt, lang, s["fact_cov"], s["false_refusal"], s["refusal_ok"], s["cite_precision"],
                    s["cited"], s.get("faithfulness", float("nan")), s.get("correctness", float("nan")),
                    round(s["latency_s"], 1)])
    save("generation", ["LLM", "Промпт", "Вопросы", "FactCov", "Ложные отказы", "Верные отказы", "CitePrec",
                        "Есть ссылки", "Faithfulness", "Correctness", "с/ответ"], out,
         f"Полный конвейер (retriever → фильтры → reranker → LLM), {len(qs_all)} вопросов. "
         f"Судья: {cfg['evaluation']['judge_model'] if args.judge else 'не использовался'}.")


# ------------------------------------------------------------------ кросс-языковой поиск
def exp_crosslingual(cfg, qs, args):
    out = []
    for model in (args.models.split(",") if args.exp == "crosslingual" else [args.embedding or cfg["embeddings"]["model"]]):
        for mode in ("dense", "bm25", "hybrid"):
            if mode != "dense" and model != (args.embedding or cfg["embeddings"]["model"]):
                continue
            for lang in ("en", "ru"):
                c = with_(cfg, **{"embeddings.model": model, "retrieval.mode": mode})
                rows, _ = run_retrieval(c, qs, lang=lang)
                a, ci = summarize(rows)
                out.append([model if mode != "bm25" else "—", mode, "английский" if lang == "en" else "русский",
                            a["hit@1"], a["hit@5"], a["mrr"], ci, a["story_hit@5"]])
    save("crosslingual", ["Модель", "Поиск", "Язык вопроса", "Hit@1", "Hit@5", "MRR", "MRR 95% ДИ", "StoryHit@5"], out,
         "Тексты книг на английском; те же вопросы заданы по-английски и по-русски.")


EXPS = {"chunking": exp_chunking, "embeddings": exp_embeddings, "hybrid": exp_hybrid, "topk": exp_topk, "filters": exp_filters,
        "reranker": exp_reranker, "generation": exp_generation, "crosslingual": exp_crosslingual}
NEEDS_ALL_QS = {"filters", "reranker", "generation"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", choices=list(EXPS) + ["all"])
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--models", default="e5-small,e5-base,bge-m3,bge-small-en,minilm-en")
    ap.add_argument("--embedding", default=None, help="модель для экспериментов, кроме embeddings")
    ap.add_argument("--rerankers", default="ms-marco-minilm,bge-reranker-base,bge-reranker-m3")
    ap.add_argument("--llms", default="qwen2.5:7b,qwen2.5:3b,gemma3:4b")
    ap.add_argument("--prompts", default="strict,basic")
    ap.add_argument("--judge", action="store_true")
    args = ap.parse_args(argv)
    cfg = load_config(None, parse_overrides(args.set))
    qs_all = load_questions(cfg)
    names = list(EXPS) if args.exp == "all" else [args.exp]
    if args.exp == "all" and not args.embedding:
        args.embedding = cfg["embeddings"]["model"]
    for n in names:
        log.info("=== эксперимент %s ===", n)
        if n == "chunking" and args.exp == "all":
            args_c = argparse.Namespace(**{**vars(args), "models": args.embedding})
            EXPS[n](cfg, answerable(qs_all), args_c)
            continue
        EXPS[n](cfg, qs_all if n in NEEDS_ALL_QS else answerable(qs_all), args)


if __name__ == "__main__":
    main()
