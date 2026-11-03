# Полный прогон на ноутбуке (Windows, PowerShell). Запуск из папки lab1:
#   powershell -ExecutionPolicy Bypass -File scripts\run_laptop.ps1
# Весь вывод пишется в run_log.txt. Длительность: ~1–1.5 ч (скачивание моделей + генерация с судьёй).
$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8   # иначе кириллица из Python превращается в «кракозябры»
$OutputEncoding = [System.Text.Encoding]::UTF8
$log = "run_log.txt"
function Step($title, $cmd) {
    Write-Host "`n=== $title ===" -ForegroundColor Cyan
    "`n=== $title ===" | Out-File -Append -Encoding utf8 $log
    Invoke-Expression "$cmd 2>&1" | ForEach-Object { $line = "$_"; Write-Host $line; $line | Out-File -Append -Encoding utf8 $log }
}

Step "1. Grabber (Project Gutenberg)"   "python cli.py grab"
Step "2. Повторный grab (всё должно быть unchanged)" "python cli.py grab"
Step "3. Предобработка"                 "python cli.py preprocess"
Step "4. Индексация в Qdrant"           "python cli.py index"
Step "5. Вопрос (en)"                   "python cli.py ask `"How did Holmes deduce that Watson had been in Afghanistan?`" --debug"
Step "6. Вопрос (ru)"                   "python cli.py ask `"Что убило Джулию Стоунер в Пёстрой ленте?`" --debug"
Step "7. Вопрос без ответа"             "python cli.py ask `"What is the name of Sherlock Holmes's mother?`" --debug"
Step "8. Эксперимент: эмбеддинги"       "python -m experiments.run embeddings --models e5-small,e5-base,bge-m3,bge-small-en,minilm-en --embedding e5-small"
Step "9. Эксперимент: chunking"         "python -m experiments.run chunking --models e5-small"
Step "10. Эксперимент: dense/BM25/hybrid" "python -m experiments.run hybrid"
Step "11. Эксперимент: top-K"           "python -m experiments.run topk"
Step "12. Эксперимент: фильтры"         "python -m experiments.run filters"
Step "13. Эксперимент: reranker"        "python -m experiments.run reranker"
Step "14. Эксперимент: кросс-языковой"  "python -m experiments.run crosslingual --models e5-small,e5-base,bge-m3"
Step "15. Эксперимент: LLM и промпты"   "python -m experiments.run generation --llms qwen2.5:7b,qwen2.5:3b,gemma3:4b --prompts strict,basic --judge"
Step "16. Итоговый прогон конвейера"    "python cli.py eval --judge"
Step "17. Графики"                      "python -m experiments.plots"
Step "18. Тесты"                        "python -m pytest -q"
Write-Host "`nГотово. Напишите в чат — результаты заберу из папки experiments\results и run_log.txt" -ForegroundColor Green
