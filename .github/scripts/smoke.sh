#!/usr/bin/env bash
# Start the whole Compose stack and check that each service answers.
#
#   bash .github/scripts/smoke.sh     (from the project folder; needs Docker)
set -euo pipefail
cd "$(dirname "$0")/../.."

export OPENAI_API_KEY=${OPENAI_API_KEY:-} AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID:-} AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY:-}
compose() { docker compose --profile monitoring "$@"; }
finish() {
    rc=$?
    [ "$rc" -ne 0 ] && compose ps -a && compose logs --tail 60
    compose down -v >/dev/null 2>&1 || true
    exit "$rc"
}
trap finish EXIT

wait_for() {
    for _ in $(seq 1 90); do
        if curl -fsS -m 5 -o /dev/null "$1" 2>/dev/null; then
            echo "ok   $1"
            return 0
        fi
        sleep 2
    done
    echo "FAIL $1"
    return 1
}

compose up -d --build
wait_for http://localhost:8000/health
wait_for http://localhost:4000/health
wait_for http://localhost:3000
# Through the dashboard's dev proxy, to the API, to the cost analyzer.
wait_for 'http://localhost:3000/api/v1/costs?start_date=2026-01-01&end_date=2026-01-31&provider=aws'
wait_for http://localhost:9090/-/ready
wait_for http://localhost:3001/api/health
