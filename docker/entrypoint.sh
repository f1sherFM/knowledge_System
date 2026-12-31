#!/bin/sh
set -eu

if [ "${1:-}" = "serve" ]; then
    # Validate before migration, never evaluate configuration as shell code.
    port=${PORT:-8000}
    case "$port" in
        *[!0-9]*|'') echo "Invalid PORT: expected 1-65535" >&2; exit 64 ;;
    esac
    if ! [ "$port" -ge 1 ] || ! [ "$port" -le 65535 ]; then
        echo "Invalid PORT: expected 1-65535" >&2
        exit 64
    fi
    set -- gunicorn knowledge_system.wsgi:application --bind "0.0.0.0:$port" --workers 3
fi

python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec "$@"
