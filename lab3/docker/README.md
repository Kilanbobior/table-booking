# Docker-образы

Dockerfile каждого сервиса лежит рядом с его кодом в `lab2/`. Код и Dockerfile'ы общие для лабораторных №2 и №3:

| Образ | Dockerfile | Что внутри |
|---|---|---|
| `booking/auth-service:1.0` | `lab2/services/auth-service/Dockerfile` | Python 3.12-slim + venv + код сервиса |
| `booking/user-service:1.0` | `lab2/services/user-service/Dockerfile` | — « — |
| `booking/restaurant-service:1.0` | `lab2/services/restaurant-service/Dockerfile` | — « — |
| `booking/booking-service:1.0` | `lab2/services/booking-service/Dockerfile` | — « — |
| `booking/payment-service:1.0` | `lab2/services/payment-service/Dockerfile` | — « — |
| `booking/notification-service:1.0` | `lab2/services/notification-service/Dockerfile` | — « — |
| `booking/gateway:1.0` | `lab2/gateway/Dockerfile` | — « — |
| `booking/frontend:1.0` | `lab2/frontend/Dockerfile` | nginx-unprivileged + статика сайта бронирования |

Собрать все образы:

```powershell
powershell -ExecutionPolicy Bypass -File lab3\docker\build-images.ps1      # Windows
./lab3/docker/build-images.sh                                              # Linux / macOS
docker images "booking/*"                                                     # размеры образов
```

## Как оптимизированы Dockerfile'ы

| Требование | Как сделано |
|---|---|
| Небольшой размер образа | **multi-stage**: в стадии `builder` зависимости ставятся в venv `/opt/venv`; в итоговый образ копируются только venv и код сервиса. pip-кэша, исходников общей библиотеки и инструментов сборки в нём нет. База — `python:3.12-slim`, без компиляторов |
| `.dockerignore` | у каждого сервиса свой `Dockerfile.dockerignore` (BuildKit). Сначала исключается всё (`*`), потом разрешаются только нужные этому сервису файлы: `libs/booking_common` и его `services/<имя>/app`. Тесты, документация, `.env`, кэши в контекст сборки не попадают |
| Кэширование слоёв | слои идут от редко меняющихся к часто меняющимся: зависимости (`requirements.txt`) → общая библиотека → код сервиса. Если изменился только код, `pip install` не повторяется, и пересборка занимает секунды |
| Нет секретов в образе | все пароли, токены и адреса передаются переменными окружения (compose: `.env`; Kubernetes: ConfigMap + Secret). В образе только код |
| Не от root | `USER 10001` (системный пользователь `svc`); фронтенд на `nginxinc/nginx-unprivileged`. В Kubernetes вдобавок `runAsNonRoot`, `readOnlyRootFilesystem`, `drop: ALL` |
| Корректный CMD | exec-форма `CMD ["uvicorn", …]`: uvicorn работает как PID 1 и сам получает SIGTERM, поэтому корректно завершается при остановке пода. `HEALTHCHECK` для docker compose |

Контекст сборки — корень `lab2`, а не папка сервиса: все сервисы используют общую библиотеку `libs/booking_common`.
Благодаря `Dockerfile.dockerignore` в контекст каждого образа всё равно попадают только его файлы.
