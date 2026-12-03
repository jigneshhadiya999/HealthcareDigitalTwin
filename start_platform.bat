@echo off
echo ============================================
echo  Healthcare Digital Twin Platform Launcher
echo  Dr. Jignesh Hadiya
echo ============================================
echo.

cd /d C:\Users\jigne\HealthcareDigitalTwin

echo [1/2] Starting FastAPI Backend on port 8000...
start "FastAPI Backend" cmd /k "cd /d C:\Users\jigne\HealthcareDigitalTwin && python -m uvicorn src.api:app --reload --port 8000"

echo Waiting 5 seconds for backend to start...
timeout /t 5 /nobreak >nul

echo [2/2] Starting Streamlit Dashboard...
start "Streamlit Dashboard" cmd /k "cd /d C:\Users\jigne\HealthcareDigitalTwin && python -m streamlit run src/dashboard.py"

echo.
echo ============================================
echo  Both servers are starting!
echo  - FastAPI API:  http://localhost:8000
echo  - Dashboard:    http://localhost:8501
echo ============================================
echo.
echo The dashboard should open in your browser automatically.
echo Close this window when done. Press any key to exit.
pause >nul
