#!/usr/bin/env bash
# Test only: two disposable containers and one unique volume, never a deployment.
set -euo pipefail
image=${1:?pass the image tag}
volume=$(docker volume create)
name="ks-ci-$RANDOM-$$"
cleanup() {
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker volume rm "$volume" >/dev/null
}
trap cleanup EXIT
args=(-e SECRET_KEY=synthetic-test-only-N7yM2a-L1bE4e-D3oW7d-V5uT6n-C9zH8i-K4pS6q)
if docker run --rm "${args[@]}" "$image" true; then
  echo 'Missing production database configuration unexpectedly accepted' >&2
  exit 1
fi
args+=(-e DATABASE_URL=sqlite:////data/knowledge.sqlite3 -v "$volume:/data" -e PORT=8237)
start() {
  docker run -d --name "$name" "${args[@]}" -p 127.0.0.1::8237 "$image" >/dev/null
  port=$(docker port "$name" 8237/tcp | cut -d: -f2)
  curl --noproxy '*' -fsS --retry 20 --retry-connrefused --retry-max-time 60 "http://127.0.0.1:$port/healthz/"
}
start
docker exec "$name" python manage.py shell -c 'from notes.services import create_note; create_note(title="Survives replacement", content="marker")'
docker rm -f "$name" >/dev/null
start
docker exec "$name" python manage.py shell -c 'from notes.models import Note; assert Note.objects.get(title="Survives replacement").content == "marker"'
