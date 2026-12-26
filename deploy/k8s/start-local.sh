#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ "$(docker context show)" == rancher-desktop ]] || { echo "Select rancher-desktop first"; exit 1; }
cluster() {
    kubectl --context rancher-desktop -n biblio-graph "$@"
}
database() {
    cluster exec -i postgres-0 -- psql -X -v ON_ERROR_STOP=1 -U postgres -d biblio_graph "$@"
}

kubectl --context rancher-desktop apply -f deploy/k8s/namespace.yaml
for secret in postgres-admin catalog-reader; do
    if [[ -z "$(cluster get secret "$secret" --ignore-not-found -o name)" ]]; then
        openssl rand -hex 32 | tr -d '\n' |
            cluster create secret generic "$secret" --from-file=password=/dev/stdin
    fi
done
cluster apply -f deploy/k8s/postgres.yaml
cluster rollout status statefulset/postgres --timeout=120s

if [[ "$(database -Atc "SELECT to_regnamespace('catalog') IS NULL")" == t ]]; then
    docker compose exec -T postgres pg_dump -U postgres -d biblio_graph -n catalog -Fc |
        cluster exec -i postgres-0 -- pg_restore -O -x -1 -U postgres -d biblio_graph
fi
database -Atc 'SELECT count(*) FROM catalog.works'
password=$(cluster get secret catalog-reader -o jsonpath='{.data.password}' | base64 -D)
[[ "$password" =~ ^[0-9a-f]{64}$ ]]
database -q <<SQL
SELECT 'CREATE ROLE biblio_reader LOGIN' WHERE NOT EXISTS
    (SELECT FROM pg_roles WHERE rolname = 'biblio_reader') \gexec
ALTER ROLE biblio_reader PASSWORD '$password';
ALTER ROLE biblio_reader SET default_transaction_read_only = on;
GRANT USAGE ON SCHEMA catalog TO biblio_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA catalog TO biblio_reader;
SQL
cluster apply -f deploy/k8s/api-deployment.yaml
cluster rollout status deployment/bibliograph-api --timeout=90s
cluster apply -f deploy/k8s/dashboard.yaml
cluster rollout status deployment/bibliograph-dashboard --timeout=90s
cluster get pods,svc,ingress
