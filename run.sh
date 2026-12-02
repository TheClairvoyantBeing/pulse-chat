#!/bin/bash
echo "========================================================"
echo " Starting PulseChat Studio (FastAPI / SSE Real-Time)"
echo "========================================================"

if python3 -c "import fastapi, uvicorn" >/dev/null 2>&1; then
    echo "[OK] FastAPI environment detected. Launching production server..."
    python3 -m uvicorn server.app:app --host 127.0.0.1 --port 8000 --reload
else
    echo "[INFO] FastAPI not installed. Launching zero-dependency standalone server..."
    python3 server/standalone_server.py
fi
