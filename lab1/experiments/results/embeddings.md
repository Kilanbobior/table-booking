# embeddings

Chunking: structure ≤200 слов с заголовком; dense-поиск (BM25 и гибрид — две последние строки). Вопросы на английском.

| Модель | Чекпойнт | Dim | Параметры | Языки | Hit@1 | Hit@5 | Recall@5 | MRR | MRR 95% ДИ | Индексация, с | Запрос, мс |
|---|---|---|---|---|---|---|---|---|---|---|---|
| e5-small | intfloat/multilingual-e5-small | 384 | 118M | multilingual,ru,ro | 0.233 | 0.512 | 0.477 | 0.351 | 0.24–0.47 | 48 | 28 |
| e5-base | intfloat/multilingual-e5-base | 768 | 278M | multilingual,ru,ro | 0.326 | 0.558 | 0.512 | 0.435 | 0.31–0.56 | 82 | 33 |
| bge-m3 | BAAI/bge-m3 | 1024 | 568M | multilingual,ru,ro | 0.233 | 0.512 | 0.477 | 0.355 | 0.25–0.47 | 3243 | 98 |
| bge-small-en | BAAI/bge-small-en-v1.5 | 384 | 33M | en | 0.279 | 0.488 | 0.442 | 0.372 | 0.25–0.50 | 567 | 31 |
| minilm-en | sentence-transformers/all-MiniLM-L6-v2 | 384 | 23M | en | 0.093 | 0.326 | 0.314 | 0.200 | 0.12–0.30 | 256 | 26 |
| BM25 (Snowball) | — | — | — | en | 0.279 | 0.465 | 0.419 | 0.363 | 0.25–0.50 | — | 8 |
| hybrid RRF (e5-small + BM25) | — | — | — | en | 0.349 | 0.558 | 0.500 | 0.443 | 0.32–0.57 | — | 36 |
