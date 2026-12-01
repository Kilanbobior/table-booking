#!/usr/bin/env bash
# Развёртывание в Minikube (Linux/macOS): ./lab3/scripts/deploy.sh
set -euo pipefail
LAB3="$(cd "$(dirname "$0")/.." && pwd)"
minikube status >/dev/null 2>&1 || minikube start --driver=docker --cpus=4 --memory=4096
for addon in storage-provisioner default-storageclass; do
  for i in 1 2 3 4 5 6; do minikube addons enable "$addon" >/dev/null 2>&1 && break; sleep 10; done
done
"$LAB3/docker/build-images.sh"
for img in auth-service user-service restaurant-service booking-service payment-service notification-service gateway frontend; do
  minikube image load "booking/${img}:1.0" --overwrite=true      # работает с любым runtime Minikube (docker/containerd)
done
SECRETS="$LAB3/k8s/secrets/secrets.env"
if [ ! -f "$SECRETS" ]; then
  grep -v '^#' "$LAB3/k8s/secrets/secrets.env.example" | grep . | while IFS='=' read -r k v; do
    [ "$v" = "change-me" ] && v="$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')"
    echo "$k=$v"
  done > "$SECRETS"
fi
kubectl apply -f "$LAB3/k8s/namespace.yaml"
kubectl -n booking create secret generic booking-secrets --from-env-file="$SECRETS" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -k "$LAB3/k8s"
kubectl -n booking rollout status statefulset/postgres --timeout=300s
kubectl -n booking rollout status statefulset/rabbitmq --timeout=300s
for d in auth-service user-service restaurant-service booking-service payment-service notification-service gateway frontend; do
  kubectl -n booking rollout status "deployment/$d" --timeout=300s
done
kubectl -n booking get pods -o wide
