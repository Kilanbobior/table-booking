# Веб-интерфейс RAG-системы. Запуск из папки lab1:
#   powershell -ExecutionPolicy Bypass -File scripts\start_gui.ps1
# Откроется браузер на http://127.0.0.1:7860 (первая загрузка моделей ~20–40 с). Остановить: Ctrl+C.
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
function OllamaUp { try { Invoke-RestMethod http://localhost:11434/api/tags -TimeoutSec 3 | Out-Null; return $true } catch { return $false } }
if (-not (OllamaUp)) {
    Write-Host "Запускаю 'ollama serve'..." -ForegroundColor Yellow
    Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden
    for ($i = 0; $i -lt 20 -and -not (OllamaUp); $i++) { Start-Sleep -Seconds 2 }
}
if (-not (OllamaUp)) { Write-Host "Ollama не отвечает — интерфейс откроется, но ответы будут без LLM." -ForegroundColor Red }
# Python из виртуального окружения проекта (.venv), где стоят torch, qdrant и остальные зависимости
$py = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
Write-Host "Python: $py" -ForegroundColor DarkGray
& $py -c "import gradio" 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host "Устанавливаю gradio..." -ForegroundColor Yellow; & $py -m pip install "gradio>=4.44,<6" }
& $py app.py
