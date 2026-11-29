#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-mock}" in
 mock) export MOCK_MODE=true; api_port=8100; web_port=3100 ;;
 live) export MOCK_MODE=false COLLECTION_ENABLED=true AI_ANALYSIS_ENABLED=true; api_port=8000; web_port=3000 ;;
 *) echo '사용법: ./run.sh [mock|live]' >&2; exit 2 ;;
esac
export API_BASE_URL="http://127.0.0.1:$api_port"
.venv/bin/uvicorn backend.app:app --host 127.0.0.1 --port "$api_port" &
api_pid=$!
trap 'kill "$api_pid" 2>/dev/null || true' EXIT
for _ in {1..30}; do
  kill -0 "$api_pid" || exit 1
  if curl -fsS "$API_BASE_URL/config" >/dev/null 2>&1; then break; fi
  sleep 1
done
if [[ "${1:-mock}" == live ]]; then
  (cd web && pnpm start -H 127.0.0.1 -p "$web_port")
else
  (cd web && pnpm dev -H 127.0.0.1 -p "$web_port")
fi
