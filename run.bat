@echo off
echo ========================================================
echo  Starting PulseChat Studio (FastAPI / SSE Real-Time)
echo ========================================================

python -c "import fastapi, uvicorn" >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] FastAPI environment detected. Launching production server...
    python -m uvicorn server.app:app --host 127.0.0.1 --port 8000 --reload
) else (
    echo [INFO] FastAPI not installed in current environment.
    echo [INFO] Booting built-in zero-dependency standalone server...
    python server/standalone_server.py
)
pause
