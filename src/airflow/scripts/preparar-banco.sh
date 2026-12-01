#!/usr/bin/env bash
set -euo pipefail

faltando=()
for variavel in AIRFLOW_DB_PASSWORD AIRFLOW_FERNET_KEY AIRFLOW_JWT_SECRET \
    AIRFLOW_API_SECRET_KEY AIRFLOW_ADMIN_PASSWORD; do
    [[ -n "${!variavel:-}" ]] || faltando+=("$variavel")
done
if ((${#faltando[@]})); then
    echo "ERRO: defina no .env: ${faltando[*]} (veja o .env.example)" >&2
    exit 1
fi
if [[ ! "$AIRFLOW_DB_PASSWORD" =~ ^[A-Za-z0-9_-]+$ ]]; then
    echo "ERRO: AIRFLOW_DB_PASSWORD vai numa URL; use só letras, números, _ e -" >&2
    exit 1
fi

psql -v ON_ERROR_STOP=1 -q -v banco_da_aplicacao="$APP_DB" <<'SQL'
\getenv senha AIRFLOW_DB_PASSWORD

SELECT 'CREATE ROLE airflow'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'airflow') \gexec

ALTER ROLE airflow WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS PASSWORD :'senha';

SELECT 'CREATE DATABASE airflow OWNER airflow'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'airflow') \gexec

REVOKE ALL ON DATABASE airflow FROM PUBLIC;
REVOKE ALL ON DATABASE :"banco_da_aplicacao" FROM PUBLIC;
SQL
echo "Banco do Airflow pronto."
