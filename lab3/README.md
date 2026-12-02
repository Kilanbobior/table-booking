# Лабораторная работа №3. Docker и Kubernetes

Сервис бронирования столиков TableBook из лабораторной №2 упакован в Docker-образы и развёрнут в Kubernetes (Minikube).
- **Бизнес-микросервисы** (6): auth, user, restaurant, booking, payment, notification.
- **Остальное**: API Gateway, сайт бронирования, PostgreSQL, RabbitMQ, Redis, Mailpit.

Код сервисов не менялся: образы одни и те же для docker compose и для Kubernetes. Различается только конфигурация,
которая приходит из переменных окружения.

## 1. Архитектура в Kubernetes

```
Браузер ── port-forward / NodePort ──► Service frontend ──► Pod frontend (nginx) ── /api ──► Service gateway
                                                                                                  │ балансировка
                                                                                      ┌───────────┴───────────┐
                                                                                 Pod gateway ×2         (Redis: rate limit)
                                                                                      │  http://<service>:8000 (DNS кластера)
        ┌──────────────┬────────────────┬──────────────────┼───────────────┬─────────────────┬──────────────────┐
  auth-service    user-service   restaurant-service ×2   booking-service ×2  payment-service  notification-service
        └──────────────┴────────────────┴────────┬─────────┴───────────────┴─────────────────┘
                                   Service postgres (StatefulSet + PVC)    Service rabbitmq (StatefulSet + PVC)
```

| Объект | Сколько | Зачем |
|---|---|---|
| `Namespace` booking | 1 | все ресурсы TableBook отдельно от остального кластера |
| `Deployment` | 10 | 6 сервисов + gateway + frontend + redis + mailpit; число реплик, образ, порты, env, ресурсы, пробы |
| `StatefulSet` + PVC | 2 | postgres и rabbitmq: стабильное имя пода и свой диск, данные переживают пересоздание пода |
| `Service` | 12 | постоянное DNS-имя и балансировка между репликами (`http://booking-service:8000`); gateway и frontend дополнительно NodePort |
| `ConfigMap` | 2 | `booking-config` (адреса сервисов, уровень логов, ретраи) и `postgres-init` (скрипт создания баз) |
| `Secret` | 1 | `booking-secrets`: пароли баз, RabbitMQ, внутренний токен, пароль администратора |
| `HorizontalPodAutoscaler` | 1, необязательный | автомасштабирование booking-service по CPU |

Реплики по умолчанию:
- `restaurant-service` ×2 и `booking-service` ×2 — на них идёт основная нагрузка: поиск свободного времени и бронирование;
- `gateway` ×2 — единственная точка входа;
- остальные по 1.

## 2. Используемые технологии

- **Docker** (multi-stage образы на `python:3.12-slim`, nginx-unprivileged) — см. [docker/README.md](docker/README.md).
- **Kubernetes** в **Minikube** (драйвер docker, работает поверх Docker Desktop).
- **kustomize**, встроенный в `kubectl` (`kubectl apply -k`): применяет все манифесты одной командой и добавляет
  namespace.
- **GitHub Actions + GitHub Container Registry + Argo CD** — CI/CD (раздел «CI/CD»).
- Инфраструктура в кластере: PostgreSQL 16, RabbitMQ 3.13, Redis 7, Mailpit.

## 3. Структура

```
lab3/
├── README.md
├── docker/                     README про Dockerfile'ы, build-images.ps1 / .sh
├── scripts/                    deploy.ps1 / deploy.sh (всё под ключ), port-forward.ps1
├── cd/                         CD: argocd-application.yaml, install-argocd.ps1, gitops/ (те же манифесты, образы из ghcr.io)
└── k8s/
    ├── kustomization.yaml      что применять
    ├── namespace.yaml
    ├── configmaps/             booking-config.yaml, postgres-init.yaml
    ├── secrets/                secrets.env.example (шаблон в Git); secrets.env — создаётся скриптом, в .gitignore
    ├── deployments/            auth, user, restaurant, booking, payment, notification, gateway, frontend
    ├── services/               те же 8
    ├── infrastructure/         postgres, rabbitmq (StatefulSet), redis, mailpit
    └── autoscaling/            booking-service-hpa.yaml (необязательно)
```

Dockerfile'ы лежат рядом с кодом сервисов в `lab2/` (`lab2/services/*/Dockerfile`, `lab2/gateway/Dockerfile`,
`lab2/frontend/Dockerfile`). `lab2` и `lab3` должны лежать в одной папке.

## 4. Установка (Windows)

1. **Docker Desktop** уже установлен (лаб. №2). `kubectl` входит в его состав.
2. **Minikube:**
   ```powershell
   winget install -e --id Kubernetes.minikube
   ```
   После установки перезапусти PowerShell.

## 5. Запуск

```powershell
cd C:\Users\kilan\Downloads
powershell -ExecutionPolicy Bypass -File lab3\scripts\deploy.ps1         # 5–10 мин в первый раз
powershell -ExecutionPolicy Bypass -File lab3\scripts\port-forward.ps1   # оставить окно открытым
```

Что делает `deploy.ps1`:
1. `minikube start --driver=docker --cpus=4 --memory=4096`.
2. Собирает 8 образов `booking/*:1.0` в Docker Desktop и загружает их в Minikube командой `minikube image load`.
   Этот способ работает с любым runtime Minikube: с версии 1.39 по умолчанию это containerd. Поэтому в манифестах
   `imagePullPolicy: Never`: образы уже лежат в кластере, registry не нужен.
3. Создаёт `k8s/secrets/secrets.env` со случайными паролями, если его ещё нет.
4. `kubectl apply -k lab3/k8s`.
5. Ждёт `rollout status` всех StatefulSet и Deployment и показывает поды.

После `port-forward.ps1`:

| Адрес | Что |
|---|---|
| http://localhost:3000 | сайт бронирования; через него же `/docs` (Swagger) |
| http://localhost:8000 | API Gateway (для `python lab2\scripts\demo.py`) |
| http://localhost:15672 | RabbitMQ (логин и пароль — `RABBITMQ_USER` / `RABBITMQ_PASSWORD` из `k8s\secrets\secrets.env`) |
| http://localhost:8025 | Mailpit, письма |

Другой способ открыть сайт: `minikube service frontend -n booking`.

**Повторный запуск** (например, на защите) — ничего ставить и собирать не нужно:

```powershell
minikube start                                                            # кластер с TableBook и данными
powershell -ExecutionPolicy Bypass -File lab3\scripts\port-forward.ps1
```

`deploy.ps1` нужен только в первый раз, после `minikube delete` или если контейнер Minikube пропал из Docker
(тогда Minikube пишет «container is missing, will recreate» и создаёт пустой кластер).

Остановить и удалить всё:

```powershell
kubectl delete namespace booking        # удалить приложение
minikube stop                        # остановить кластер (minikube delete — удалить совсем)
```

## 6. Configuration: ConfigMap и Secret

**ConfigMap `booking-config`** — всё несекретное. Адреса — это DNS-имена Kubernetes Services, а не `localhost`:

| Ключ | Значение |
|---|---|
| `AUTH_URL`, `USER_SERVICE_URL`, `RESTAURANT_SERVICE_URL`, `BOOKING_SERVICE_URL`, `PAYMENT_SERVICE_URL`, `NOTIFICATION_SERVICE_URL` | `http://<имя>-service:8000` |
| `DB_HOST`, `DB_PORT` | `postgres`, `5432` |
| `RABBITMQ_HOST`, `BROKER` | `rabbitmq`, `rabbitmq` |
| `REDIS_URL` | `redis://redis:6379/0` |
| `SMTP_HOST`, `SMTP_PORT` | `mailpit`, `1025` |
| `LOG_LEVEL`, `DB_CONNECT_RETRIES`, `BROKER_CONNECT_RETRIES`, `ADMIN_EMAIL` | `INFO`, `60`, `60`, `admin@example.com` |

**Secret `booking-secrets`** содержит:
- `POSTGRES_PASSWORD` и `<SERVICE>_DB_PASSWORD` — свой пароль у каждой базы;
- `RABBITMQ_USER` и `RABBITMQ_PASSWORD`;
- `INTERNAL_TOKEN`;
- `ADMIN_PASSWORD`.

В Git лежит только шаблон `secrets.env.example`. Настоящий `secrets.env` со случайными паролями генерирует
`deploy.ps1`, и он исключён через `.gitignore`. Из этого файла скрипт создаёт Secret командой
`kubectl -n booking create secret generic booking-secrets --from-env-file=…`. В Git Secret не попадает ни в каком виде.

Строка подключения к БД собирается в манифесте из ConfigMap и Secret подстановкой переменных Kubernetes, поэтому
пароль не появляется ни в образе, ни в ConfigMap:

```yaml
- name: DB_PASSWORD
  valueFrom: { secretKeyRef: { name: booking-secrets, key: BOOKING_DB_PASSWORD } }
- name: DATABASE_URL
  value: postgresql+asyncpg://booking_svc:$(DB_PASSWORD)@$(DB_HOST):$(DB_PORT)/booking_db
```

## 7. Health checks и ресурсы

Каждый сервис отдаёт `GET /health` (процесс жив) и `GET /ready` (БД и брокер доступны, у booking-service ещё и
соседи). В манифестах используются три пробы:

| Проба | Путь | Что делает Kubernetes |
|---|---|---|
| `startupProbe` | `/health`, до 3 мин | пока сервис при старте ждёт Postgres и RabbitMQ, остальные пробы не проверяются, и под не убивается раньше времени |
| `livenessProbe` | `/health` каждые 10 с | 3 неудачи подряд → контейнер перезапускается |
| `readinessProbe` | `/ready` каждые 5 с | нет связи с БД или брокером → под временно исключается из Service, и трафик на него не идёт |

У Postgres, RabbitMQ и Redis пробы через их собственные утилиты (`pg_isready`, `rabbitmq-diagnostics`,
`redis-cli ping`), у Mailpit — проверка TCP-порта, у фронтенда — `/healthz`.

**Ресурсы.** Python-сервис в покое занимает около 70–90 МБ, поэтому:
- requests `50m` CPU / `96Mi` — по ним планировщик выбирает узел;
- limits `300–500m` / `256Mi` — потолок: при превышении памяти контейнер перезапускается, CPU ограничивается.

| Компонент | requests | limits |
|---|---|---|
| Postgres | 100m / 128Mi | 1 / 512Mi |
| RabbitMQ | 100m / 256Mi | 1 / 768Mi |
| Redis, Mailpit | 10–20m / 32Mi | 200m / 128Mi |
| frontend | 10m / 16Mi | 200m / 64Mi |

Всё вместе помещается в Minikube с 4 ГБ памяти.

**Безопасность подов:**
- `runAsNonRoot`, `runAsUser: 10001`;
- `readOnlyRootFilesystem`;
- `allowPrivilegeEscalation: false`, `capabilities: drop: [ALL]`.

**Обновление без простоя:** `RollingUpdate` с `maxUnavailable: 0`.

## CI/CD

Workflow `.github/workflows/ci-cd.yml` в корне репозитория. Результаты видны во вкладке **Actions** на GitHub.

```
git push ──► CI: тесты lab1 · unit-тесты lab2 · docker compose + e2e · проверка манифестов · деплой в kind
                  │ (всё зелёное и это ветка main)
                  ▼
             CD: publish — образы 8 сервисов → ghcr.io/kilanbobior/table-booking:<сервис>-<sha>
                  ▼
                 release — коммит в lab3/cd/gitops/kustomization.yaml с новыми тегами образов
                  ▼
             Argo CD в Minikube замечает коммит в main → rolling update подов (без простоя)
```

**CI** проверяет каждый push:
- 17 тестов lab1;
- 68 unit-тестов lab2;
- всю систему в docker compose со сквозными тестами;
- манифесты Kubernetes;
- настоящий деплой в кластер kind: бронирование, e2e, масштабирование до 3 реплик, восстановление удалённого пода.

**CD устроен по модели GitOps (pull):**
- GitHub не имеет доступа к кластеру, и это не нужно;
- источник правды — Git: в `lab3/cd/gitops` записано, какие версии образов должны работать;
- Argo CD внутри кластера сам забирает изменения из репозитория и приводит кластер к этому состоянию;
- если поменять что-то в кластере руками, Argo CD вернёт как в Git (`selfHeal`).

Этот способ работает и для локального Minikube, до которого GitHub достучаться не может.

### Подключить CD (один раз)

1. Сделать push в `main` и дождаться в Actions зелёного пайплайна. Job'ы `CD · publish` и `CD · release` выложат
   образы и закоммитят их теги.
2. Сделать пакет образов публичным, чтобы кластер мог их скачать без пароля: GitHub → профиль → **Packages** →
   `table-booking` → **Package settings** → **Change visibility** → **Public**.
3. Обновить локальную копию (`git pull`) и установить Argo CD в Minikube:
   ```powershell
   powershell -ExecutionPolicy Bypass -File lab3\cd\install-argocd.ps1
   ```
   Скрипт ставит Argo CD, создаёт Secret и подключает Application `table-booking`
   (`repoURL` — адрес из `git remote origin`, путь `lab3/cd/gitops`). В конце он печатает пароль
   от веб-интерфейса.

### Показать CD на защите

```powershell
kubectl -n argocd get applications                     # table-booking  Synced  Healthy
kubectl -n argocd port-forward svc/argocd-server 8080:443   # https://localhost:8080, логин admin: дерево ресурсов
# любое изменение кода → git commit → git push
# → Actions: CI → publish → release (коммит «cd: deploy <sha>»)
# → через 1–3 минуты Argo CD обновит поды:
kubectl -n booking get pods -w
kubectl -n booking get deployment booking-service -o jsonpath="{.spec.template.spec.containers[0].image}"   # новый тег
```

Локальный способ (`scripts/deploy.ps1`, образы `booking/*:1.0` прямо в Minikube) и GitOps-способ — два варианта
развёртывания одного и того же. Если установлен Argo CD, он управляет namespace `booking` и приводит его к версии из Git.

## 8. Демонстрация (на защите)

```powershell
kubectl -n booking get pods -o wide                 # 1. все поды (по 2 у restaurant, booking, gateway)
kubectl -n booking get services                     # 2. сервисы и их ClusterIP / NodePort
kubectl -n booking get deployments,statefulsets     # 3. Deployments: READY 2/2 и т.д.
kubectl -n booking logs deploy/booking-service        # 4. JSON-логи (одного пода)
kubectl -n booking logs -l app.kubernetes.io/name=booking-service --prefix --tail=20   #    логи всех реплик сразу

# 5. работа API: настоящие запросы
python lab2\scripts\demo.py                      # сценарий бронирования через gateway (нужен port-forward)
#    или сайт http://localhost:3000

# 6. масштабирование
kubectl -n booking scale deployment booking-service --replicas=3
kubectl -n booking get pods -l app.kubernetes.io/name=booking-service -w      # появляется третий под (Ctrl+C)
kubectl -n booking get endpoints booking-service      # Service теперь балансирует на 3 адреса
#    сделать пару броней на сайте → в логах видно, что запросы обработали разные реплики:
kubectl -n booking logs -l app.kubernetes.io/name=booking-service --prefix --tail=5

# 7. восстановление
kubectl -n booking get pods -l app.kubernetes.io/name=payment-service
kubectl -n booking delete pod <имя-пода-payment-service>
kubectl -n booking get pods -w                      # Deployment сразу создаёт новый под; через ~10 с он Ready
```

Ещё можно показать:
- **Readiness на деле:** `kubectl -n booking scale statefulset postgres --replicas=0`. Через несколько секунд поды
  сервисов станут `0/1 READY`, потому что `/ready` не может выполнить `SELECT 1`, а Service перестанет слать им
  трафик. После `--replicas=1` они сами вернутся в балансировку. Данные сохранятся: они лежат на PVC.
- **Автомасштабирование:**
  ```powershell
  minikube addons enable metrics-server
  kubectl apply -f lab3\k8s\autoscaling\booking-service-hpa.yaml
  kubectl -n booking get hpa
  ```

## 9. Тестирование

**Что проверяется автоматически при каждом push** (GitHub Actions, раздел «CI/CD»):
- все манифесты собираются `kustomize build` и проходят строгую проверку схем Kubernetes 1.31 (`kubeconform -strict`);
- настоящий деплой в кластер **kind**: все StatefulSet и Deployment доходят до `rollout status`, затем через
  gateway проходят `demo.py` и 18 сквозных тестов, `booking-service` масштабируется до 3 реплик, удалённый под
  payment-service пересоздаётся;
- unit-тесты lab2 (68) и e2e (18) в docker compose.

**Работа с несколькими репликами.** Для этого в lab2 сделано:
- создание администратора и демо-ресторанов безопасно при параллельном старте реплик;
- ключи JWT загружаются из БД, поэтому токен, выданный одной репликой auth-service, принимает другая;
- `FOR UPDATE SKIP LOCKED` в outbox: две реплики не отправят одно событие дважды;
- подбор столика под блокировкой строки ресторана: две реплики restaurant-service не отдадут один столик дважды.

**Что проверить на своём кластере** (это и есть демонстрация):
- после `deploy.ps1` все поды `Running` и `READY 1/1`;
- `demo.py` проходит;
- масштабирование и восстановление пода работают.

## 10. Результаты и выводы

- Каждый из 6 бизнес-сервисов, gateway и сайт собираются в отдельный небольшой образ. Образы multi-stage,
  запускаются не от root и не содержат секретов.
- Всё приложение разворачивается в Kubernetes одной командой: инфраструктура и 8 Deployment'ов.
- Сервисы общаются через Kubernetes Services по DNS-именам. Конфигурация вынесена в ConfigMap, пароли — в Secret.
- Kubernetes сам следит за состоянием:
  - перезапускает зависший контейнер (liveness);
  - не пускает трафик в неготовый под (readiness);
  - создаёт новый под взамен удалённого (Deployment / ReplicaSet);
  - масштабирует сервис одной командой.
- Горизонтальное масштабирование работает без изменения кода, потому что сервисы stateless:
  - состояние хранится в Postgres и Redis;
  - события раздаются конкурирующим потребителям одной очереди RabbitMQ;
  - outbox защищён от двойной отправки;
  - двойное бронирование исключено блокировкой строки в Postgres.
- Ограничения учебного развёртывания:
  - один экземпляр Postgres и RabbitMQ без репликации (в продакшене — управляемая БД или оператор);
  - схема БД создаётся при старте сервиса, а не миграциями;
  - Ingress не настроен: для Minikube на Windows проще port-forward.

## 11. Вопросы защиты — коротко

| Вопрос | Ответ |
|---|---|
| **Чем Docker отличается от VM?** | VM эмулирует целый компьютер со своим ядром ОС (гигабайты, минуты на старт). Контейнер — изолированный процесс на общем ядре хоста: свои файловая система, сеть и процессы (namespaces), ограничения ресурсов (cgroups). Весит мегабайты и стартует за секунды |
| **Зачем Kubernetes?** | docker compose запускает контейнеры на одной машине и не следит за ними. Kubernetes держит заданное состояние: N реплик, перезапуск упавших, балансировка, обновление без простоя, масштабирование, конфигурация и секреты, работа на кластере из многих машин |
| **Что делает Deployment?** | описывает желаемое состояние (образ, реплики, env, ресурсы, пробы). Через ReplicaSet поддерживает нужное число подов и выполняет rolling update |
| **Что делает Service?** | даёт группе подов постоянное DNS-имя и IP (`booking-service:8000`) и балансирует запросы между готовыми подами. Поды пересоздаются с новыми IP, а адрес Service не меняется |
| **Зачем ConfigMap и Secret?** | чтобы конфигурацию можно было менять без пересборки образа, и один образ работал везде. Secret отделяет пароли от обычных настроек: отдельные права доступа, не попадает в Git и в образ |
| **Что происходит при удалении Pod?** | ReplicaSet видит, что подов меньше, чем `replicas`, и создаёт новый. Пока новый не прошёл readinessProbe, Service шлёт трафик на оставшиеся реплики |
| **Как Kubernetes понимает, что сервис работает?** | по пробам: liveness `/health` (жив ли процесс), readiness `/ready` (готов ли принимать запросы: БД, брокер), startup (даёт время на запуск) |
| **Как приложение масштабируется?** | `kubectl scale deployment booking-service --replicas=3` или HPA по CPU. Сервисы stateless, поэтому новые реплики сразу берут часть запросов (через Service) и часть событий (конкурирующие потребители одной очереди RabbitMQ) |
| **Что будет при падении одного сервиса?** | Kubernetes перезапустит его. Пока его нет: синхронные вызовы к нему → 503 у gateway; события для него ждут в его очереди RabbitMQ; остальные сервисы работают (подробно — lab2/docs/architecture.md) |
