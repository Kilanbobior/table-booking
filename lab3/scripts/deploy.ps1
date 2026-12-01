# Развёртывание всего TableBook в Minikube одной командой (Windows PowerShell):
#   powershell -ExecutionPolicy Bypass -File lab3\scripts\deploy.ps1
# 1) запускает Minikube  2) собирает образы в Docker Desktop и загружает их в Minikube  3) создаёт secrets.env со случайными
# паролями (если его ещё нет) и Secret booking-secrets из него  4) kubectl apply -k k8s  5) ждёт готовности всех Deployment'ов.
param([int]$Cpus = 4, [int]$MemoryMb = 4096)
$ErrorActionPreference = "Continue"     # ошибки внешних команд проверяем по $LASTEXITCODE
$lab3 = Split-Path -Parent $PSScriptRoot
$k8s = Join-Path $lab3 "k8s"
if (-not (Get-Command kubectl -ErrorAction SilentlyContinue)) { function kubectl { minikube kubectl -- @args } }

Write-Host "`n[1/5] Minikube" -ForegroundColor Cyan
minikube status *> $null
if ($LASTEXITCODE -ne 0) {
    minikube start --driver=docker --cpus=$Cpus --memory=$MemoryMb
    if ($LASTEXITCODE -ne 0) { throw "minikube start не удался" }
}
# хранилище для PVC (Postgres, RabbitMQ): при старте Minikube эти дополнения иногда не успевают включиться
foreach ($addon in "storage-provisioner", "default-storageclass") {
    for ($i = 0; $i -lt 6; $i++) {
        minikube addons enable $addon *> $null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep 10
    }
}

Write-Host "`n[2/5] Сборка образов в Docker Desktop и загрузка их в Minikube (imagePullPolicy: Never)" -ForegroundColor Cyan
& (Join-Path $lab3 "docker\build-images.ps1")
if (-not $?) { throw "Сборка образов не удалась" }
foreach ($img in "auth-service", "user-service", "restaurant-service", "booking-service", "payment-service",
                 "notification-service", "gateway", "frontend") {
    Write-Host "   minikube image load booking/${img}:1.0"
    minikube image load "booking/${img}:1.0" --overwrite=true
    if ($LASTEXITCODE -ne 0) { throw "Не удалось загрузить образ booking/${img}:1.0 в Minikube" }
}

Write-Host "`n[3/5] Секреты" -ForegroundColor Cyan
$secrets = Join-Path $k8s "secrets\secrets.env"
if (-not (Test-Path $secrets)) {
    $lines = Get-Content (Join-Path $k8s "secrets\secrets.env.example") | Where-Object { $_ -and -not $_.StartsWith("#") } | ForEach-Object {
        $k, $v = $_ -split "=", 2
        if ($v -eq "change-me") { $v = ([guid]::NewGuid().ToString("N")).Substring(0, 24) }
        "$k=$v"
    }
    [IO.File]::WriteAllText($secrets, (($lines -join "`n") + "`n"))     # UTF-8 без BOM, переводы строк LF
    Write-Host "   создан $secrets (случайные пароли, в Git не попадает)"
} else { Write-Host "   уже есть $secrets" }
kubectl apply -f (Join-Path $k8s "namespace.yaml")
kubectl -n booking create secret generic booking-secrets --from-env-file=$secrets --dry-run=client -o yaml | kubectl apply -f -
if ($LASTEXITCODE -ne 0) { throw "Не удалось создать Secret booking-secrets" }

Write-Host "`n[4/5] kubectl apply -k k8s" -ForegroundColor Cyan
kubectl apply -k $k8s
if ($LASTEXITCODE -ne 0) { throw "kubectl apply не удался" }

Write-Host "`n[5/5] Ожидание готовности (первый запуск 2–4 минуты)" -ForegroundColor Cyan
kubectl -n booking rollout status statefulset/postgres --timeout=300s
kubectl -n booking rollout status statefulset/rabbitmq --timeout=300s
foreach ($d in "auth-service", "user-service", "restaurant-service", "booking-service", "payment-service", "notification-service", "gateway", "frontend") {
    kubectl -n booking rollout status deployment/$d --timeout=300s
}
kubectl -n booking get pods -o wide
Write-Host "`nГотово. Открыть сайт:  powershell -ExecutionPolicy Bypass -File lab3\scripts\port-forward.ps1" -ForegroundColor Green
