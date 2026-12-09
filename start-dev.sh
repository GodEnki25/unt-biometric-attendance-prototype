
#!/bin/bash

set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

BACKEND_PID=""
EXPO_PID=""

# ==========================================================
# CLEANUP
# ==========================================================

cleanup() {
    local exit_code=$?

    trap - EXIT INT TERM

    echo
    echo "====================================="
    echo " Stopping GeoFace Services"
    echo "====================================="

    if [ -n "$EXPO_PID" ]; then
        kill "$EXPO_PID" 2>/dev/null || true
    fi

    if [ -n "$BACKEND_PID" ]; then
        kill "$BACKEND_PID" 2>/dev/null || true
    fi

    echo "Expo and FastAPI stopped."
    echo "Tile38 remains running in Docker."
    echo

    exit "$exit_code"
}

trap cleanup INT TERM

echo "====================================="
echo " GeoFace - Local Development Startup"
echo "====================================="
echo

# ==========================================================
# CHECK DOCKER
# ==========================================================

echo "[1/5] Checking Docker..."

if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Docker is not running."
    echo "Start Docker Desktop or the Docker service."
    exit 1
fi

# ==========================================================
# START TILE38
# ==========================================================

echo "[2/5] Starting Tile38..."

docker compose \
    -f "$ROOT/backend/docker-compose.yml" \
    up -d

# ==========================================================
# CHECK BACKEND ENVIRONMENT
# ==========================================================

echo "[3/5] Checking backend environment..."

cd "$ROOT"

if [ ! -f "$ROOT/backend/.venv/bin/activate" ]; then
    echo "ERROR: Python virtual environment not found."
    echo "Follow the backend setup instructions in README.md."
    exit 1
fi

source "$ROOT/backend/.venv/bin/activate"

if ! python -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))'; then
    echo "ERROR: GeoFace requires Python 3.12."
    exit 1
fi

# Generate a local JWT secret if no .env file exists.
if [ ! -f "$ROOT/.env" ]; then
    echo "Generating local authentication configuration..."

    python -c 'import secrets; print("JWT_SECRET=" + secrets.token_hex(32))' > "$ROOT/.env"

    chmod 600 "$ROOT/.env"
fi

# Initialize the database if it does not exist.
if [ ! -f "$ROOT/backend/database/attendance.db" ]; then
    echo "Initializing SQLite database..."

    python "$ROOT/backend/database/init_db.py"
fi

# ==========================================================
# START FASTAPI
# ==========================================================

echo "[4/5] Starting FastAPI..."

python -m uvicorn backend.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 1 &

BACKEND_PID=$!

trap cleanup EXIT

echo "Waiting for backend to become available..."

until curl -fsS http://127.0.0.1:8000/ >/dev/null 2>&1; do
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
        echo "ERROR: FastAPI failed to start."
        exit 1
    fi

    sleep 2
done

echo "Backend is running."

# ==========================================================
# START EXPO
# ==========================================================

echo "[5/5] Starting Expo..."

cd "$ROOT/react_demo/reactDemo"

if [ ! -d "node_modules" ]; then
    echo "ERROR: Frontend dependencies are not installed."
    echo "Run npm install in react_demo/reactDemo."
    exit 1
fi

echo
echo "====================================="
echo " GeoFace Services"
echo "====================================="
echo
echo "FastAPI:  http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"
echo "Tile38:   localhost:9851"
echo
echo "Mobile devices must use the backend host's LAN IP."
echo "Configure the IP in constants/api.ts."
echo
echo "Press Ctrl+C to stop the application."
echo "====================================="
echo

npx expo start --lan
