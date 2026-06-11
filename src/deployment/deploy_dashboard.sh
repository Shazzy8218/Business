#!/usr/bin/env bash
# =============================================================================
# MatchSMB — Deploy Dashboard (Port 3000)
# =============================================================================
# Starts the MatchSMB owner monitoring dashboard on port 3000.
# This is the team's single public surface.
#
# Usage:
#   ./deploy_dashboard.sh          # Start in background
#   ./deploy_dashboard.sh --stop   # Stop the running instance
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
PORT=3000
PID_FILE="/tmp/matchsmb-dashboard.pid"
LOG_FILE="/tmp/matchsmb-dashboard.log"

stop_dashboard() {
    if [ -f "${PID_FILE}" ]; then
        PID=$(cat "${PID_FILE}")
        if kill -0 "${PID}" 2>/dev/null; then
            echo "Stopping dashboard (PID: ${PID})..."
            kill "${PID}"
            rm -f "${PID_FILE}"
            echo "Dashboard stopped."
        else
            echo "Dashboard not running (stale PID file)."
            rm -f "${PID_FILE}"
        fi
    else
        echo "Dashboard not running."
    fi
}

start_dashboard() {
    # Check if already running
    if [ -f "${PID_FILE}" ] && kill -0 "$(cat "${PID_FILE}")" 2>/dev/null; then
        echo "Dashboard already running (PID: $(cat "${PID_FILE}")). Use --stop to stop it first."
        exit 0
    fi

    echo "Starting MatchSMB Dashboard on port ${PORT}..."
    echo "Logs: ${LOG_FILE}"

    cd "${PROJECT_ROOT}"

    # Set the port via environment
    export FLASK_PORT=${PORT}
    export DASHBOARD_PORT=${PORT}
    export PYTHONPATH="${PROJECT_ROOT}:${PROJECT_ROOT}/src"

    # Start dashboard in background
    nohup python -c "
import sys
sys.path.insert(0, '${PROJECT_ROOT}')
sys.path.insert(0, '${PROJECT_ROOT}/src')
from src.dashboard.app import run_dashboard
import os
os.environ['DASHBOARD_PORT'] = '${PORT}'
os.environ['DASHBOARD_HOST'] = '0.0.0.0'
run_dashboard()
" > "${LOG_FILE}" 2>&1 &

    PID=$!
    echo "${PID}" > "${PID_FILE}"
    echo "Dashboard started (PID: ${PID})"

    # Wait a moment and check it's running
    sleep 2
    if kill -0 "${PID}" 2>/dev/null; then
        echo "Dashboard is running on http://0.0.0.0:${PORT}"
        curl -s -o /dev/null -w "Health check: HTTP %{http_code}\n" http://localhost:${PORT}/health || echo "Waiting for startup..."
    else
        echo "Dashboard failed to start. Check logs: ${LOG_FILE}"
        exit 1
    fi
}

case "${1:-}" in
    --stop|-s)
        stop_dashboard
        ;;
    --restart|-r)
        stop_dashboard
        sleep 1
        start_dashboard
        ;;
    *)
        start_dashboard
        ;;
esac