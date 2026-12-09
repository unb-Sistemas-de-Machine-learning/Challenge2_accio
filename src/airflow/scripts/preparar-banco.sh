#!/usr/bin/env bash
set -euo pipefail

faltando=()
for variavel in AIRFLOW_DB_PASSWORD AIRFLOW_FERNET_KEY AIRFLOW_JWT_SECRET \
    AIRFLOW_API_SECRET_KEY AIRFLOW_ADMIN_PASSWORD AIRFLOW_LEITURA_PASSWORD AIRFLOW_RECEITAS_PASSWORD; do
    [[ -n "${!variavel:-}" ]] || faltando+=("$variavel")
done
if ((${#faltando[@]})); then
    echo "ERRO: defina no .env: ${faltando[*]} (veja o .env.example)" >&2
    exit 1
fi
for variavel in AIRFLOW_DB_PASSWORD AIRFLOW_LEITURA_PASSWORD AIRFLOW_RECEITAS_PASSWORD; do
    if [[ ! "${!variavel}" =~ ^[A-Za-z0-9_-]+$ ]]; then
        echo "ERRO: $variavel vai numa URL; use só letras, números, _ e -" >&2
        exit 1
    fi
done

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

\getenv senha_leitura AIRFLOW_LEITURA_PASSWORD

SELECT 'CREATE ROLE airflow_leitura'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'airflow_leitura') \gexec

ALTER ROLE airflow_leitura WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS PASSWORD :'senha_leitura';
ALTER ROLE airflow_leitura SET default_transaction_read_only = on;

GRANT CONNECT ON DATABASE :"banco_da_aplicacao" TO airflow_leitura;
GRANT USAGE ON SCHEMA public TO airflow_leitura;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO airflow_leitura;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO airflow_leitura;

\getenv senha_receitas AIRFLOW_RECEITAS_PASSWORD

SELECT 'CREATE ROLE airflow_receitas'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'airflow_receitas') \gexec

ALTER ROLE airflow_receitas WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS PASSWORD :'senha_receitas';

GRANT CONNECT ON DATABASE :"banco_da_aplicacao" TO airflow_receitas;
GRANT USAGE, CREATE ON SCHEMA public TO airflow_receitas;
ALTER DEFAULT PRIVILEGES FOR ROLE airflow_receitas IN SCHEMA public
    GRANT SELECT ON TABLES TO airflow_leitura;

SELECT format('ALTER TABLE %I OWNER TO airflow_receitas', tablename)
FROM pg_tables
WHERE schemaname = 'public'
  AND tablename IN ('receitas', 'alimentos_nutricao', 'mapa_ingredientes',
                    'classificacao_receitas') \gexec
SQL
echo "Banco do Airflow pronto."
