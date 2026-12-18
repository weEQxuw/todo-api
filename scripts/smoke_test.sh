#!/usr/bin/env bash
# Smoke tests for todo-api after deploy. Usage: smoke_test.sh [port]
set -e

PORT=${1:-18000}
BASE_URL="http://127.0.0.1:${PORT}"

echo "Smoke tests: ${BASE_URL}"

echo "1/5 health..."
HEALTH=$(curl -sf "$BASE_URL/health")
echo "$HEALTH" | grep -q '"status":"ok"' || { echo "FAIL: health $HEALTH"; exit 1; }

echo "2/5 create todo..."
CREATE=$(curl -sf -X POST "$BASE_URL/todos" -H "Content-Type: application/json" -d '{"title":"smoke","description":"check"}')
TODO_ID=$(echo "$CREATE" | python3 -c 'import sys,json;print(json.load(sys.stdin)["id"])')
[ -n "$TODO_ID" ] || { echo "FAIL: create $CREATE"; exit 1; }

echo "3/5 get todo..."
curl -sf "$BASE_URL/todos/$TODO_ID" | grep -q '"title":"smoke"' || { echo "FAIL: get"; exit 1; }

echo "4/5 list todos..."
curl -sf "$BASE_URL/todos" | grep -q '"title":"smoke"' || { echo "FAIL: list"; exit 1; }

echo "5/5 delete todo..."
curl -sf -X DELETE "$BASE_URL/todos/$TODO_ID" | grep -q 'Deleted' || { echo "FAIL: delete"; exit 1; }

echo "SMOKE OK"
