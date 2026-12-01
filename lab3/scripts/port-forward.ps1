# Доступ к TableBook из браузера Windows (Minikube с драйвером docker не открывает NodePort наружу напрямую).
# Запускает kubectl port-forward в фоне; закрыть — Ctrl+C в этом окне.
#   сайт        http://localhost:3000   (через неё же /api и /docs — запросы идут в Service gateway, балансируются)
#   gateway     http://localhost:8000   (для scripts/demo.py из lab2)
#   RabbitMQ    http://localhost:15672  (логин и пароль — RABBITMQ_USER / RABBITMQ_PASSWORD из k8s\secrets\secrets.env)
#   Mailpit     http://localhost:8025
$useMinikube = -not (Get-Command kubectl -ErrorAction SilentlyContinue)     # нет kubectl → «minikube kubectl --»
$forwards = @("svc/frontend 3000:8080", "svc/gateway 8000:8000", "svc/rabbitmq 15672:15672", "svc/mailpit 8025:8025")
$jobs = foreach ($f in $forwards) {
    $target, $ports = $f -split " "
    Start-Job -ArgumentList $target, $ports, $useMinikube -ScriptBlock {
        param($t, $p, $mk)
        while ($true) {                       # port-forward обрывается при пересоздании пода — перезапускаем
            if ($mk) { minikube kubectl -- -n booking port-forward $t $p 2>&1 | Out-Null }
            else { kubectl -n booking port-forward $t $p 2>&1 | Out-Null }
            Start-Sleep 2
        }
    }
}
Start-Sleep 3
Write-Host "Витрина:  http://localhost:3000`nSwagger:  http://localhost:3000/docs`nGateway:  http://localhost:8000`nRabbitMQ: http://localhost:15672`nMailpit:  http://localhost:8025" -ForegroundColor Green
Write-Host "(port-forward работает, пока открыто это окно; Ctrl+C — остановить)"
try { while ($true) { Start-Sleep 5 } } finally { $jobs | Stop-Job; $jobs | Remove-Job }
