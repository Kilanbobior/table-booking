#!/usr/bin/env bash
# Сборка Docker-образов всех сервисов (Linux/macOS). В Minikube их загружает scripts/deploy.sh (minikube image load).
set -euo pipefail
LAB2="$(cd "$(dirname "$0")/../../lab2" && pwd)"
cd "$LAB2"
for spec in auth-service:services/auth-service user-service:services/user-service restaurant-service:services/restaurant-service \
            booking-service:services/booking-service payment-service:services/payment-service \
            notification-service:services/notification-service gateway:gateway frontend:frontend; do
  name="${spec%%:*}"; dir="${spec#*:}"
  echo "=== booking/${name}:1.0 ==="
  docker build -f "$dir/Dockerfile" -t "booking/${name}:1.0" .
done
docker images 'booking/*'
