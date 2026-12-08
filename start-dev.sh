#!/usr/bin/env bash
set -e

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRONTEND="$ROOT/react_demo/reactDemo"

case "${1:-}" in
    -h|--help)
        cat <<'HELP'
Usage:
  bash start-dev.sh [Expo options]  Start Expo (defaults to --tunnel).
  bash start-dev.sh --backend      Start the local FastAPI server on port 8000.

Run the backend and Expo in separate terminals for local development.
Expo uses the API_BASE defined in react_demo/reactDemo/constants/api.ts.
HELP
        exit 0
        ;;
    --backend)
        [[ $# -eq 1 ]] || fail 'Usage: bash start-dev.sh --backend'
        case "$(uname -s)" in
            MINGW*|MSYS*|CYGWIN*) python_path=Scripts/python.exe ;;
            Darwin|Linux) python_path=bin/python ;;
            *) fail 'Run this script with Bash on macOS, Windows Git Bash, or WSL.' ;;
        esac

        cd "$ROOT"
        for venv in .venv312 .venv backend/.venv backend/venv; do
            python="$ROOT/$venv/$python_path"
            if [[ -x "$python" ]] &&
                "$python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' 2>/dev/null; then
                printf 'Starting FastAPI on port 8000 using %s\n' "$python"
                exec "$python" -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 1
            fi
        done

        if [[ "$python_path" == Scripts/* ]]; then
            printf '%s\n' 'Create the environment from the repo root with: py -3.12 -m venv .venv312'
        else
            printf '%s\n' 'Create the environment from the repo root with: python3.12 -m venv .venv312'
        fi
        fail "Python 3.12 virtual environment required. Then run .venv312/$python_path -m pip install -r backend/requirements.txt"
        ;;
esac

cd "$FRONTEND"
command -v node >/dev/null 2>&1 || fail 'Node.js is required to start Expo.'
[[ -f node_modules/expo/bin/cli ]] || fail "Install Expo dependencies with npm ci in $FRONTEND."

api_base="$(sed -nE 's/^[[:space:]]*export[[:space:]]+const[[:space:]]+API_BASE[[:space:]]*=[[:space:]]*"([^"]+)".*/\1/p' constants/api.ts)"
if [[ -n "$api_base" ]]; then
    printf 'Frontend API: %s\n' "$api_base"
else
    printf '%s\n' 'See constants/api.ts for the frontend API address.'
fi

if [[ $# -eq 0 ]]; then
    set -- --tunnel
fi
exec node node_modules/expo/bin/cli start "$@"
