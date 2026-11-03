# Lab 1 — RAG-система по книгам о Шерлоке Холмсе

Вопросно-ответная система по всему канону о Шерлоке Холмсе (А. Конан Дойл, 9 книг, 56 рассказов + 4 повести,
≈ 658 тыс. слов, английский текст, Project Gutenberg). Отвечает только по найденным фрагментам книг и даёт
ссылки на рассказ/главу. Если ответа в книгах нет, так и говорит. Вопросы принимаются на английском и русском.

Отчёт с экспериментами и выводами: **REPORT.md**.

## Архитектура

```
PG catalog (csv.gz) ─► Grabber ─► разбиение на рассказы/главы ─► очистка ─► chunking ─► e5-small ─► Qdrant (+ BM25)
   + зеркала PG        manifest:    (по оглавлению книги)          нормализация  structure ≤200 слов
                       new/changed/unchanged/deleted                              + «Книга › Рассказ»
                                                                                       │
Вопрос ─► hybrid RRF (dense + BM25), top-20 ─► фильтры ─► reranker ms-marco-MiniLM ─► top-5
                                          (dedup, ≤3 на рассказ)   (RU: bge-reranker-v2-m3)  │
                                                                                            ▼
                              LLM qwen2.5:7b (Ollama), strict-промпт ─► ответ со ссылками [n] + источники
```

| Модуль | Где | Что делает |
|---|---|---|
| Grabber | `src/grabber/gutenberg.py` | отбор книг по метаданным каталога PG, одна редакция на название, зеркала с паузой 2 с, срез шапки/лицензии, manifest (new / changed / unchanged / deleted), ретраи, офлайн-режим |
| Предобработка | `src/preprocessing/` | `book_parser.py` — книга → рассказы/главы по оглавлению, дедупликация; `cleaning.py` — нормализация; `chunking.py` — fixed / overlap / paragraph / structure |
| Эмбеддинги | `src/embeddings/encoder.py` | sentence-transformers или ONNX Runtime; префиксы `query:`/`passage:` (e5), CLS/mean pooling |
| Retrieval | `src/retrieval/` | Qdrant (локальный режим) + кэш векторов, BM25 со стеммингом, гибрид RRF |
| Фильтры | `src/filtering/filters.py` | порог cosine, мин. длина, дубликаты, лимит на рассказ, метаданные |
| Reranker | `src/reranking/reranker.py` | cross-encoder; модель выбирается по языку вопроса |
| Генерация | `src/generation/` | промпты strict/basic, Ollama или OpenAI-совместимый API, распознавание отказа и ссылок |
| Конвейер | `src/pipeline.py` | всё вместе + 3 слоя защиты от галлюцинаций |
| Оценка | `src/evaluation/`, `data/eval/questions.jsonl` | 53 вопроса 5 типов (EN+RU), Hit@K / Recall@K / MRR / FactCov / отказы, LLM-судья |
| Эксперименты | `experiments/run.py`, `plots.py` | chunking, embeddings, hybrid, topk, filters, reranker, generation, crosslingual → `experiments/results/` |

## Установка (Windows, PowerShell)

```powershell
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cu121   # с GPU; без GPU: pip install torch
pip install -r requirements.txt
# LLM: установить Ollama (https://ollama.com), затем
ollama pull qwen2.5:7b
```

## Запуск

```powershell
python cli.py grab                 # скачать/обновить книги (повторный запуск: только изменения)
python cli.py grab --offline       # без сети, из сохранённых копий
python cli.py preprocess           # рассказы → чанки (data/processed)
python cli.py index                # эмбеддинги → Qdrant (data/index)
python cli.py ask "How did Holmes deduce that Watson had been in Afghanistan?"
python cli.py ask "Как звали мать Шерлока Холмса?" --debug     # нет в книгах → отказ; --debug показывает поиск
python cli.py chat                 # диалог
python cli.py eval --judge         # оценка на 53 вопросах
python cli.py --set retrieval.top_k=10 --set reranker.enabled=false ask "..."   # любой параметр из CLI
python -m pytest -q                # 17 тестов (без сети и моделей)
```

**Веб-интерфейс** для демонстрации: `powershell -ExecutionPolicy Bypass -File scripts\start_gui.ps1`
(или `python app.py`) → http://127.0.0.1:7860. Вкладки: «Вопрос» (ответ, источники, кандидаты retriever'а с
оценками, отброшенное фильтрами, контекст после reranker'а; настройки поиска/промпта/модели меняются на лету;
для вопросов из набора оценки — эталон и ✓ у фрагментов с ответом), «strict vs basic» (два промпта на одном
контексте), «Эксперименты» (таблицы и графики), «Корпус» (что скачал grabber).

Все эксперименты одной командой (≈ 3 ч на ноутбуке с GPU 4–6 ГБ):
`powershell -ExecutionPolicy Bypass -File scripts\run_laptop.ps1`; только LLM-часть — `scripts\run_llm.ps1`.

## Структура

```
lab1/
├── README.md, REPORT.md, requirements.txt, cli.py, app.py (веб-интерфейс)
├── configs/        default.yaml (итоговая конфигурация), models.yaml (модели эмбеддингов и reranker'ов)
├── src/            grabber, preprocessing, embeddings, retrieval, filtering, reranking, generation, evaluation
├── data/           raw (книги + manifest), processed (рассказы, чанки), index (Qdrant), eval (вопросы)
├── experiments/    run.py, plots.py, results/ (таблицы .md/.json, графики .png, ответы моделей .jsonl)
├── scripts/        run_laptop.ps1, run_rest.ps1, run_llm.ps1, start_gui.ps1
└── tests/          grabber, preprocessing, pipeline (на маленьких фикстурах)
```

`data/raw`, `data/processed`, `data/index` создаются командами выше и в архив не входят.
