"""Веб-интерфейс для демонстрации RAG-системы (Gradio).

  python app.py            → откроется http://127.0.0.1:7860

Вкладки:
  «Вопрос»       — ответ + источники + как система искала (кандидаты, фильтры, reranker, тайминги);
                   настройки поиска и генерации меняются на лету, без перезапуска;
  «strict vs basic» — один и тот же контекст, два промпта рядом (демонстрация защиты от галлюцинаций);
  «Эксперименты» — таблицы и графики из experiments/results;
  «Корпус»       — что скачал grabber и как разбито на чанки.
"""
from __future__ import annotations

import copy
import json
import threading
import time

import gradio as gr
import requests

from src.common import load_config, path, read_jsonl
from src.evaluation.metrics import relevant
from src.generation.llm import LLM, cited, is_refusal
from src.generation.prompts import REFUSAL, build_messages, lang_of
from src.pipeline import RAGPipeline

CFG = load_config()
TYPES = {"factoid": "простой факт", "lookup": "поиск конкретной информации", "procedural": "как было сделано",
         "context": "понимание контекста", "unanswerable": "ответа нет в книгах"}

_lock = threading.Lock()
_pipe: RAGPipeline | None = None
_llms: dict[str, LLM] = {}


def pipe() -> RAGPipeline:
    """Один конвейер на всё приложение: индекс, BM25 и reranker'ы грузятся один раз.
    Создаём его в extractive-режиме, LLM подключаем на каждый запрос (можно менять модель)."""
    global _pipe
    if _pipe is None:
        c = copy.deepcopy(CFG)
        c["generation"]["backend"] = "extractive"
        c["retrieval"]["mode"] = "hybrid"          # BM25 строится всегда — режим переключается на лету
        c["reranker"]["enabled"] = True
        _pipe = RAGPipeline(c)
        _pipe.cfg["generation"] = copy.deepcopy(CFG["generation"])
    return _pipe


def get_llm(model: str) -> LLM:
    if model not in _llms:
        llm = LLM(CFG, model=model)
        llm.check()
        _llms[model] = llm
    return _llms[model]


def ollama_models() -> list[str]:
    try:
        tags = requests.get(f"{CFG['generation']['base_url']}/api/tags", timeout=3).json()
        names = sorted(m["name"] for m in tags.get("models", []))
        return names or [CFG["generation"]["model"]]
    except requests.RequestException:
        return [CFG["generation"]["model"]]


# ── вопросы из набора оценки ────────────────────────────────────────────────────────────────────────
QUESTIONS = read_jsonl(path(CFG["evaluation"]["questions"]))
BY_TEXT = {}
for q in QUESTIONS:
    BY_TEXT[q["question"].strip()] = q
    if q.get("question_ru"):
        BY_TEXT[q["question_ru"].strip()] = q


def example_choices(lang: str) -> list[str]:
    out = []
    for q in QUESTIONS:
        text = q["question_ru"] if lang == "ru" and q.get("question_ru") else q["question"]
        out.append(f"[{TYPES.get(q['type'], q['type'])}] {text}")
    return out


def pick_example(choice: str | None) -> str:
    return choice.split("] ", 1)[1] if choice and "] " in choice else (choice or "")


# ── применение настроек к общему конвейеру ──────────────────────────────────────────────────────────
def configure(mode, top_k, use_reranker, top_n, min_cos, max_per_unit):
    p = pipe()
    p.cfg["retrieval"]["top_k"] = int(top_k)
    p.retriever.mode = mode
    p.cfg["reranker"]["top_n"] = int(top_n)
    p.cfg["filters"]["min_score"] = float(min_cos) if min_cos and float(min_cos) > 0 else None
    p.cfg["filters"]["max_per_unit"] = int(max_per_unit)
    if use_reranker:
        if p.reranker is None:
            from src.reranking.reranker import Reranker
            p.reranker = Reranker(p.cfg)
    else:
        p.reranker = None
    return p


def short(t: str, n: int = 220) -> str:
    t = " ".join(t.split())
    return t if len(t) <= n else t[:n] + "…"


def section(c: dict) -> str:
    return " › ".join(c["section"])


def retrieval_tables(res, q):
    ctx_ids = {h.chunk["chunk_id"] for h in res.context}
    cand = []
    for r, h in enumerate(res.retrieved, 1):
        rel = ("✓" if relevant(h.chunk, q) else "") if q else ""
        cand.append([r, None if h.dense is None else round(h.dense, 3), round(h.score, 4), rel,
                     "→ в контекст" if h.chunk["chunk_id"] in ctx_ids else "", section(h.chunk), short(h.chunk["body"])])
    ctx = []
    for n, h in enumerate(res.context, 1):
        rel = ("✓" if relevant(h.chunk, q) else "") if q else ""
        ctx.append([n, None if h.rerank is None else round(h.rerank, 3), rel, section(h.chunk), short(h.chunk["body"], 400)])
    dropped = [[d["chunk_id"], d["reason"]] for d in res.dropped]
    return cand, ctx, dropped


def answer_md(res, model, prompt, t_gen) -> str:
    lines = []
    if res.refused:
        lines.append("### 🚫 Отказ\n")
    lines.append(res.answer)
    if res.sources:
        lines.append("\n**Источники:**" + ("" if res.cited_ok else " _(модель не поставила ссылок — показан весь контекст)_"))
        for s in res.sources:
            lines.append(f"- **[{s['n']}]** {' › '.join(s['section'])} — [{s['url']}]({s['url']})")
    elif res.refused:
        lines.append("\n_Источники не показываются: в найденных фрагментах ответа нет._")
    tm = ", ".join(f"{k.replace('_s', '')} {v:.2f} с" for k, v in res.timings.items())
    lines.append(f"\n<sub>{model or 'без LLM (extractive)'} · промпт {prompt} · {tm}</sub>")
    return "\n".join(lines)


def reference_md(q) -> str:
    if not q:
        return "_Свой вопрос — эталона нет. Вопросы из набора оценки показывают эталон и отмечают ✓ фрагменты с ответом._"
    ev = "; ".join(f"«{e}»" for e in q.get("evidence", [])) or "—"
    return (f"**Тип:** {TYPES.get(q['type'], q['type'])}  \n**Эталонный ответ:** {q.get('answer', '—')}  \n"
            f"**Ключевые факты:** {', '.join(q.get('facts', [])) or '—'}  \n**Где в книге (evidence):** {ev}")


def ask(question, mode, top_k, use_reranker, top_n, min_cos, max_per_unit, prompt, model, use_llm):
    question = (question or "").strip()
    if not question:
        raise gr.Error("Введите вопрос или выберите пример")
    q = BY_TEXT.get(question)
    with _lock:
        p = configure(mode, top_k, use_reranker, top_n, min_cos, max_per_unit)
        p.cfg["generation"]["prompt"] = prompt
        p.llm = None
        if use_llm:
            try:
                p.llm = get_llm(model)
            except RuntimeError as e:
                gr.Warning(f"{e}. Показан ответ без LLM (лучший фрагмент).")
        t = time.perf_counter()
        res = p.answer(question)
        t_gen = time.perf_counter() - t
    cand, ctx, dropped = retrieval_tables(res, q)
    summary = (f"Retriever ({mode}) вернул **{len(res.retrieved)}** кандидатов → после фильтров **{len(res.filtered)}** "
               f"(отброшено {len(res.dropped)}) → в контекст LLM **{len(res.context)}**"
               + (" (после reranker'а)" if use_reranker else " (без reranker'а)")
               + (f". Язык вопроса: {'русский' if lang_of(question) == 'ru' else 'английский'}."))
    return (answer_md(res, p.llm.model if p.llm else None, prompt, t_gen), reference_md(q), summary, cand, ctx, dropped)


def compare(question, mode, top_k, use_reranker, top_n, model):
    question = (question or "").strip()
    if not question:
        raise gr.Error("Введите вопрос или выберите пример")
    q = BY_TEXT.get(question)
    with _lock:
        p = configure(mode, top_k, use_reranker, top_n, 0, CFG["filters"]["max_per_unit"])
        try:
            llm = get_llm(model)
        except RuntimeError as e:
            raise gr.Error(str(e))
        _, _, _, ctx, _ = p.retrieve_context(question)
    outs = []
    for prompt in ("strict", "basic"):
        if not ctx:
            outs.append(REFUSAL[lang_of(question)])
            continue
        t = time.perf_counter()
        ans = llm.chat(build_messages(question, ctx, prompt))
        dt = time.perf_counter() - t
        tag = "🚫 отказ" if is_refusal(ans) else (f"ссылки: {cited(ans, len(ctx))}" if cited(ans, len(ctx)) else "⚠️ без ссылок")
        outs.append(f"{ans}\n\n<sub>{tag} · {dt:.1f} с</sub>")
    ctx_md = "\n".join(f"**[{n}]** {section(h.chunk)} — {short(h.chunk['body'], 300)}" for n, h in enumerate(ctx, 1))
    return outs[0], outs[1], reference_md(q), ctx_md


# ── вкладки с результатами ──────────────────────────────────────────────────────────────────────────
RES = path("experiments/results")
EXPERIMENTS = [("chunking", "Chunking", "chunking_mrr.png"), ("embeddings", "Эмбеддинги", None),
               ("hybrid", "Dense / BM25 / гибрид", "hybrid_mrr.png"), ("topk", "Top-K", None),
               ("filters", "Фильтры (порог cosine)", "filters_threshold.png"),
               ("reranker", "Reranker", "reranker_mrr.png"), ("generation", "Генерация", "generation.png"),
               ("crosslingual", "Вопросы EN vs RU", None), ("pipeline_eval", "Итоговый конвейер", None)]


def corpus_md() -> str:
    mp = path(CFG["grabber"]["raw_dir"]) / "manifest.json"
    up = path(CFG["preprocessing"]["processed_dir"]) / "units.json"
    man = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    uj = json.loads(up.read_text(encoding="utf-8")) if up.exists() else {}
    units = uj.get("units", []) if isinstance(uj, dict) else uj
    words = sum(int(u.get("words", 0)) for u in units)
    lines = ["### Корпус",
             f"Источник: Project Gutenberg (каталог + официальные зеркала). Рассказов и глав: **{len(units)}**, "
             f"слов: **{words:,}**".replace(",", " ") + f", чанков в индексе: **{len(pipe().retriever.index.chunks)}**."]
    runs = man.get("runs", [])
    if runs:
        r = runs[-1]
        c = r.get("counts", {})
        lines += ["", f"**Последний запуск grabber'а** ({r.get('finished_at', '')[:16].replace('T', ' ')}): "
                  f"новых {c.get('new', 0)}, изменённых {c.get('changed', 0)}, без изменений {c.get('unchanged', 0)}, "
                  f"удалённых {c.get('deleted', 0)}, пропущено других редакций {c.get('skipped_editions', 0)}."]
        if r.get("skipped"):
            lines += [""] + [f"- пропущено #{x['id']}: {x['reason']}" for x in r["skipped"]]
    docs = man.get("documents", {})
    if docs:
        lines += ["", "| Документ | Книга | Статус | Обновлено |", "|---|---|---|---|"]
        for gid, d in docs.items():
            n = gid.split(":")[-1]
            lines.append(f"| [{gid}](https://www.gutenberg.org/ebooks/{n}) | {d.get('title', '')} | {d.get('status', '')} "
                         f"| {str(d.get('updated_at', ''))[:10]} |")
    dups = uj.get("duplicates", []) if isinstance(uj, dict) else []
    if dups:
        lines += ["", f"Дубликатов рассказов отброшено при разбиении: **{len(dups)}** "
                  "(отдельные издания рассказов, уже входящих в сборники)."]
    by_book: dict[str, list] = {}
    for u in units:
        by_book.setdefault(u.get("book_title", "?"), []).append(u)
    if by_book:
        lines += ["", "### Рассказы и главы"]
        for b, us in by_book.items():
            lines.append(f"<details><summary><b>{b}</b> — {len(us)}</summary>\n\n"
                         + "\n".join(f"- {u.get('title', '')} ({u.get('words', '?')} слов)" for u in us)
                         + "\n</details>\n")
    return "\n".join(lines)


def build_ui():
    models = ollama_models()
    default_model = CFG["generation"]["model"] if CFG["generation"]["model"] in models else models[0]
    r, f, g = CFG["retrieval"], CFG["filters"], CFG["reranker"]
    with gr.Blocks(title="RAG · Шерлок Холмс", theme=gr.themes.Soft()) as ui:
        gr.Markdown("# 🔎 RAG-система по книгам о Шерлоке Холмсе\n"
                    "9 книг А. Конан Дойла (Project Gutenberg, англ.) · гибридный поиск e5-small + BM25 · Qdrant · "
                    "cross-encoder reranker · Qwen2.5 через Ollama. Вопросы — на английском или русском.")
        with gr.Tab("Вопрос"):
            with gr.Row():
                with gr.Column(scale=3):
                    lang = gr.Radio(["en", "ru"], value="en", label="Язык примеров")
                    ex = gr.Dropdown(example_choices("en"), label="Пример из набора оценки (53 вопроса, 5 типов)",
                                     value=None, filterable=True)
                    question = gr.Textbox(label="Вопрос", lines=2,
                                          placeholder="How did Holmes deduce that Watson had been in Afghanistan?")
                    with gr.Row():
                        btn = gr.Button("Спросить", variant="primary")
                        gr.Button("Нет в книгах: мать Холмса").click(
                            lambda: "What is the name of Sherlock Holmes's mother?", None, question)
                with gr.Column(scale=2):
                    with gr.Accordion("Настройки", open=False):
                        mode = gr.Radio(["hybrid", "dense", "bm25"], value=r["mode"], label="Поиск")
                        top_k = gr.Slider(1, 50, value=r["top_k"], step=1, label="top-K кандидатов retriever'а")
                        use_rr = gr.Checkbox(value=g["enabled"], label="Reranker (cross-encoder)")
                        top_n = gr.Slider(1, 10, value=g["top_n"], step=1, label="Фрагментов в контекст LLM (top-N)")
                        min_cos = gr.Slider(0, 0.9, value=f["min_score"] or 0, step=0.005,
                                            label="Порог cosine (0 — без порога)")
                        mpu = gr.Slider(1, 10, value=f["max_per_unit"], step=1, label="Макс. фрагментов из одного рассказа")
                        prompt = gr.Radio(["strict", "basic"], value=CFG["generation"]["prompt"], label="Промпт")
                        model = gr.Dropdown(models, value=default_model, label="LLM (Ollama)", allow_custom_value=True)
                        use_llm = gr.Checkbox(value=True, label="Генерировать ответ LLM (иначе — лучший фрагмент)")
            with gr.Row():
                with gr.Column(scale=3):
                    answer = gr.Markdown(label="Ответ")
                with gr.Column(scale=2):
                    ref = gr.Markdown()
            summary = gr.Markdown()
            with gr.Accordion("Контекст, переданный LLM (после фильтров и reranker'а)", open=True):
                ctx = gr.Dataframe(headers=["[n]", "rerank", "ответ?", "Где", "Текст"], wrap=True,
                                   column_widths=["5%", "8%", "7%", "25%", "55%"])
            with gr.Accordion("Все кандидаты retriever'а", open=False):
                cand = gr.Dataframe(headers=["#", "cosine", "score", "ответ?", "", "Где", "Текст"], wrap=True,
                                    column_widths=["4%", "7%", "7%", "6%", "9%", "22%", "45%"])
            with gr.Accordion("Отброшено фильтрами", open=False):
                dropped = gr.Dataframe(headers=["chunk_id", "причина"], wrap=True)
            ex.change(pick_example, ex, question)
            lang.change(lambda l: gr.update(choices=example_choices(l), value=None), lang, ex)
            ins = [question, mode, top_k, use_rr, top_n, min_cos, mpu, prompt, model, use_llm]
            outs = [answer, ref, summary, cand, ctx, dropped]
            btn.click(ask, ins, outs)
            question.submit(ask, ins, outs)

        with gr.Tab("strict vs basic"):
            gr.Markdown("Одинаковый контекст, два промпта. **strict** отвечает только по фрагментам, ставит ссылки и "
                        "отказывается, если ответа нет; **basic** просто просит ответить. Попробуйте вопросы типа "
                        "«ответа нет в книгах».")
            ex2 = gr.Dropdown(example_choices("en"), label="Пример", value=None, filterable=True)
            q2 = gr.Textbox(label="Вопрос", value="Did Sherlock Holmes have any children?")
            b2 = gr.Button("Сравнить", variant="primary")
            with gr.Row():
                a_strict = gr.Markdown(label="strict")
                a_basic = gr.Markdown(label="basic")
            with gr.Row():
                gr.Markdown("⬆ **strict**")
                gr.Markdown("⬆ **basic**")
            ref2 = gr.Markdown()
            with gr.Accordion("Контекст", open=False):
                ctx2 = gr.Markdown()
            ex2.change(pick_example, ex2, q2)
            b2.click(compare, [q2, mode, top_k, use_rr, top_n, model], [a_strict, a_basic, ref2, ctx2])

        with gr.Tab("Эксперименты"):
            for name, title, img in EXPERIMENTS:
                md = RES / f"{name}.md"
                if not md.exists():
                    continue
                with gr.Accordion(title, open=False):
                    gr.Markdown(md.read_text(encoding="utf-8"))
                    if img and (RES / img).exists():
                        gr.Image(str(RES / img), show_label=False, show_download_button=False)

        with gr.Tab("Корпус"):
            gr.Markdown(corpus_md())
    return ui


if __name__ == "__main__":
    print("Загрузка индекса и моделей…")
    pipe()
    build_ui().launch(inbrowser=True)
