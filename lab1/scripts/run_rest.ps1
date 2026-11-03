# Продолжение прогона без шагов 1–3 и 5–7 (книги скачаны, чанки готовы). Запуск из папки lab1:
#   powershell -ExecutionPolicy Bypass -File scripts\run_rest.ps1
$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$log = "run_log_rest.txt"
function Step($title, $cmd) {
    Write-Host "`n=== $title ===" -ForegroundColor Cyan
    "`n=== $title ===" | Out-File -Append -Encoding utf8 $log
    Invoke-Expression "$cmd 2>&1" | ForEach-Object { $line = "$_"; Write-Host $line; $line | Out-File -Append -Encoding utf8 $log }
}
Step "4. Индексация в Qdrant"           "python cli.py index"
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
Write-Host "`nГотово. Напишите в чат." -ForegroundColor Green
