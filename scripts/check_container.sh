#!/usr/bin/env bash
# Test only: two disposable containers and one unique volume, never a deployment.
set -euo pipefail
image=${1:?pass the image tag}
volume=$(docker volume create)
name="ks-ci-$RANDOM-$$"
cleanup() {
  local status=$?
  if ((status != 0)); then
    docker logs "$name" >&2 || true
  fi
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker volume rm "$volume" >/dev/null
}
trap cleanup EXIT
args=(-e DEBUG=False -e SECRET_KEY=synthetic-test-only-N7yM2a-L1bE4e-D3oW7d-V5uT6n-C9zH8i-K4pS6q)
if missing_db_log=$(docker run --rm "${args[@]}" -e DATABASE_URL= "$image" true 2>&1); then
  echo 'Missing production database configuration unexpectedly accepted' >&2
  exit 1
else
  missing_db_status=$?
fi
if [[ $missing_db_status != 1 ]] || ! grep -Fq 'Production requires DATABASE_URL' <<< "$missing_db_log"; then
  printf 'Unexpected failure in missing database check (exit %s):\n%s\n' "$missing_db_status" "$missing_db_log" >&2
  exit 1
fi
echo 'Missing production database configuration correctly rejected.'

args+=(-e DATABASE_URL=sqlite:////data/knowledge.sqlite3 -v "$volume:/data" -e PORT=8237)
start() {
  local response port
  docker run -d --name "$name" "${args[@]}" -p 127.0.0.1::8237 "$image" >/dev/null
  port=$(docker port "$name" 8237/tcp | cut -d: -f2)
  local deadline=$((SECONDS + 60))
  # Docker publishes the port before migrations/static collection and Gunicorn
  # complete. Early requests may fail with ECONNRESET, not just ECONNREFUSED.
  while ((SECONDS < deadline)); do
    if [[ $(docker inspect --format '{{.State.Running}}' "$name") != true ]]; then
      echo 'Container exited before becoming ready.' >&2
      return 1
    fi
    if response=$(curl --noproxy '*' -fsS --connect-timeout 1 --max-time 2 \
        --write-out $'\n%{http_code}' "http://127.0.0.1:$port/healthz/" 2>/dev/null) &&
        [[ ${response##*$'\n'} == 200 ]] &&
        python3 -c 'import json, sys; data = json.load(sys.stdin); assert data == {"status": "ok", "service": "knowledge_system"}' \
          <<< "${response%$'\n'*}" 2>/dev/null; then
      printf '%s\n' "${response%$'\n'*}"
      return 0
    fi
    sleep 1
  done
  echo 'Container health check timed out after 60s.' >&2
  return 1
}
start
docker exec "$name" python manage.py shell -c 'from notes.services import create_note; create_note(title="Survives replacement", content="marker")'
docker rm -f "$name" >/dev/null
start
docker exec "$name" python manage.py shell -c 'from notes.models import Note; assert Note.objects.get(title="Survives replacement").content == "marker"'
