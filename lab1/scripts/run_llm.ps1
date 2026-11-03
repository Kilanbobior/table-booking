# LLM-часть прогона: проверочные вопросы, эксперимент с LLM, итоговая оценка, графики.
# Запуск из папки lab1:  powershell -ExecutionPolicy Bypass -File scripts\run_llm.ps1
$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$log = "run_log_llm.txt"
function Step($title, $cmd) {
    Write-Host "`n=== $title ===" -ForegroundColor Cyan
    "`n=== $title ===" | Out-File -Append -Encoding utf8 $log
    Invoke-Expression "$cmd 2>&1" | ForEach-Object { $line = "$_"; Write-Host $line; $line | Out-File -Append -Encoding utf8 $log }
}
function OllamaUp { try { Invoke-RestMethod http://localhost:11434/api/tags -TimeoutSec 3 | Out-Null; return $true } catch { return $false } }

# 0. Ollama должна быть запущена: если не отвечает — запускаем сервер в фоне
if (-not (OllamaUp)) {
    Write-Host "Ollama не запущена — запускаю 'ollama serve'..." -ForegroundColor Yellow
    Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden
    for ($i = 0; $i -lt 20 -and -not (OllamaUp); $i++) { Start-Sleep -Seconds 2 }
}
if (-not (OllamaUp)) { Write-Host "Ollama так и не ответила. Откройте приложение Ollama и запустите скрипт снова." -ForegroundColor Red; exit 1 }
$have = (Invoke-RestMethod http://localhost:11434/api/tags).models.name
foreach ($m in "qwen2.5:7b", "qwen2.5:3b", "gemma3:4b") {
    if ($have -notcontains $m) { Write-Host "Нет модели $m — скачиваю" -ForegroundColor Yellow; ollama pull $m }
}

Step "5. Вопрос (en)"                   "python cli.py ask `"How did Holmes deduce that Watson had been in Afghanistan?`" --debug"
Step "6. Вопрос (ru)"                   "python cli.py ask `"Что убило Джулию Стоунер в Пёстрой ленте?`" --debug"
Step "7. Вопрос без ответа"             "python cli.py ask `"What is the name of Sherlock Holmes's mother?`" --debug"
Step "15. Эксперимент: LLM и промпты"   "python -m experiments.run generation --llms qwen2.5:7b,qwen2.5:3b,gemma3:4b --prompts strict,basic --judge"
Step "16. Итоговый прогон конвейера"    "python cli.py eval --judge"
Step "17. Графики"                      "python -m experiments.plots"
Write-Host "`nГотово. Напишите в чат." -ForegroundColor Green
