#!/bin/sh
# Database per service: у каждого сервиса своя база и свой пользователь Postgres. Пользователь сервиса —
# владелец только своей базы; подключаться к чужим базам ему запрещено (REVOKE CONNECT … FROM PUBLIC).
# Один сервер Postgres — компромисс для ноутбука; логически базы полностью разделены и любую можно
# вынести на отдельный сервер, поменяв только DATABASE_URL сервиса.
set -e
for svc in auth user restaurant booking payment notification; do
  pass_var="$(echo "$svc" | tr a-z A-Z)_DB_PASSWORD"
  eval "pass=\${$pass_var:-${svc}_pass}"
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<SQL
CREATE USER ${svc}_svc WITH PASSWORD '${pass}';
CREATE DATABASE ${svc}_db OWNER ${svc}_svc;
REVOKE CONNECT ON DATABASE ${svc}_db FROM PUBLIC;
GRANT CONNECT ON DATABASE ${svc}_db TO ${svc}_svc;
SQL
  echo "created ${svc}_db"
done
