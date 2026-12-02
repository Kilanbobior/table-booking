# CD: устанавливает Argo CD в Minikube и подключает его к репозиторию (GitOps). Один раз:
#   powershell -ExecutionPolicy Bypass -File lab3\cd\install-argocd.ps1
# Дальше развёртывание идёт само: git push → GitHub Actions (тесты, образы в ghcr.io, коммит с новыми тегами)
# → Argo CD видит коммит в main и обновляет поды в кластере.
$ErrorActionPreference = "Continue"
$lab3 = Split-Path -Parent $PSScriptRoot
$k8s = Join-Path $lab3 "k8s"
if (-not (Get-Command kubectl -ErrorAction SilentlyContinue)) { function kubectl { minikube kubectl -- @args } }

Write-Host "`n[1/4] Minikube" -ForegroundColor Cyan
minikube status *> $null
if ($LASTEXITCODE -ne 0) { minikube start --driver=docker --cpus=4 --memory=4096 }
foreach ($addon in "storage-provisioner", "default-storageclass") {
    for ($i = 0; $i -lt 6; $i++) { minikube addons enable $addon *> $null; if ($LASTEXITCODE -eq 0) { break }; Start-Sleep 10 }
}

Write-Host "`n[2/4] Argo CD" -ForegroundColor Cyan
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
if ($LASTEXITCODE -ne 0) { throw "Не удалось установить Argo CD" }
kubectl -n argocd rollout status deployment/argocd-server --timeout=300s
kubectl -n argocd rollout status deployment/argocd-repo-server --timeout=300s
kubectl -n argocd rollout status statefulset/argocd-application-controller --timeout=300s

Write-Host "`n[3/4] Secret booking-secrets (в Git его нет — создаётся здесь)" -ForegroundColor Cyan
$secrets = Join-Path $k8s "secrets\secrets.env"
if (-not (Test-Path $secrets)) {
    $lines = Get-Content (Join-Path $k8s "secrets\secrets.env.example") | Where-Object { $_ -and -not $_.StartsWith("#") } | ForEach-Object {
        $k, $v = $_ -split "=", 2
        if ($v -eq "change-me") { $v = ([guid]::NewGuid().ToString("N")).Substring(0, 24) }
        "$k=$v"
    }
    [IO.File]::WriteAllText($secrets, (($lines -join "`n") + "`n"))
}
kubectl apply -f (Join-Path $k8s "namespace.yaml")
kubectl -n booking create secret generic booking-secrets --from-env-file=$secrets --dry-run=client -o yaml | kubectl apply -f -

# адрес репозитория берём из git remote origin — Argo CD будет следить именно за ним
$repo = (git -C $PSScriptRoot remote get-url origin) -replace '^git@github\.com:', 'https://github.com/'
if (-not $repo) { $repo = "https://github.com/Kilanbobior/table-booking.git" }
if (-not $repo.EndsWith(".git")) { $repo += ".git" }
Write-Host "`n[4/4] Application table-booking → $repo, путь lab3/cd/gitops" -ForegroundColor Cyan
(Get-Content (Join-Path $PSScriptRoot "argocd-application.yaml") -Raw) -replace 'repoURL: \S+', "repoURL: $repo" | kubectl apply -f -

$pw = kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}"
$pw = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($pw))
Write-Host "`nГотово. Argo CD сам развернёт TableBook из Git (1–3 мин). Следить:" -ForegroundColor Green
Write-Host "   kubectl -n argocd get applications            # SYNC STATUS: Synced, HEALTH: Healthy"
Write-Host "   kubectl -n booking get pods"
Write-Host "Веб-интерфейс Argo CD:"
Write-Host "   kubectl -n argocd port-forward svc/argocd-server 8080:443     → https://localhost:8080"
Write-Host "   логин admin, пароль: $pw"
