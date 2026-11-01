# Распределённые системы — лабораторные работы

Автор: Киливник Андрей, группа SI-232.

| Лабораторная | Тема | Папка |
|---|---|---|
| №1 | Собственная RAG-система по книгам о Шерлоке Холмсе: grabber, chunking, эмбеддинги, гибридный поиск, reranker, LLM, оценка | [lab1](lab1/README.md) |
| №2 | Микросервисный сервис бронирования столиков в ресторанах (TableBook): 6 сервисов, API Gateway, PostgreSQL, RabbitMQ, Redis, docker compose | [lab2](lab2/README.md) |
| №3 | Docker и Kubernetes: оптимизированные образы, манифесты, ConfigMap/Secret, health checks, масштабирование в Minikube | [lab3](lab3/README.md) |

Код лабораторной №3 — это сервисы лабораторной №2: Dockerfile'ы лежат рядом с кодом в `lab2/`, манифесты
Kubernetes и скрипты развёртывания — в `lab3/`.

## CI/CD

`.github/workflows/ci-cd.yml` (вкладка **Actions** на GitHub):
- **CI** на каждый push: тесты lab1 и lab2, вся система в docker compose со сквозными тестами, проверка
  Kubernetes-манифестов и настоящий деплой в кластер kind (бронирование, масштабирование, восстановление пода);
- **CD** на push в `main` после зелёного CI: образы всех сервисов публикуются в GitHub Container Registry,
  новые теги коммитятся в `lab3/cd/gitops`, и Argo CD в Kubernetes сам разворачивает новую версию (GitOps).

Подробно — [lab3/README.md](lab3/README.md#cicd).

Секреты в репозиторий не попадают: `.env` и `lab3/k8s/secrets/secrets.env` исключены, в Git только шаблоны.
