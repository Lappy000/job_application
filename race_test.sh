#!/usr/bin/env sh
set -eu

BASE_URL="${BASE_URL:-http://localhost:8000}"
USER="${USER:-master_1}"
COOKIES="${COOKIES:-./.race_cookies.txt}"

echo "[1/4] Login as ${USER}"
curl -s -c "${COOKIES}" -X POST -d "username=${USER}" "${BASE_URL}/auth/login-username" > /dev/null

echo "[2/4] Find an ASSIGNED request for current master"
REQ_ID=$(curl -s -b "${COOKIES}" -H "Accept: application/json" "${BASE_URL}/api/master/requests" \
  | python -c "import json,sys; items=json.load(sys.stdin).get('items',[]); \
for it in items:\
  if it.get('status')=='assigned':\
    print(it.get('id'));\
    raise SystemExit(0);\
raise SystemExit(1)" )

echo "Using request id: ${REQ_ID}"

echo "[3/4] Fire two parallel TAKE requests"
OUT1="./.race_1.txt"
OUT2="./.race_2.txt"

curl -s -b "${COOKIES}" -H "Accept: application/json" -X POST "${BASE_URL}/master/requests/${REQ_ID}/take" -w "\nHTTP=%{http_code}\n" > "${OUT1}" &
PID1=$!
curl -s -b "${COOKIES}" -H "Accept: application/json" -X POST "${BASE_URL}/master/requests/${REQ_ID}/take" -w "\nHTTP=%{http_code}\n" > "${OUT2}" &
PID2=$!
wait "$PID1" || true
wait "$PID2" || true

echo "[4/4] Results (expect: one HTTP=200 and one HTTP=409)"
echo "--- request #1 ---"
cat "${OUT1}"
echo "--- request #2 ---"
cat "${OUT2}"
