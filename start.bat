@echo off
echo ========================================================
echo   Starting ResuAgent: AI Career Roadmap Generator
echo ========================================================

echo Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "ResuAgent - Backend API" cmd /k "python run.py"

echo Starting Vite React Frontend on http://localhost:5173 ...
start "ResuAgent - Frontend Dev Server" cmd /k "cd frontend && npm run dev"

echo Waiting 3 seconds for servers to initialize...
timeout /t 3 /nobreak >nul

echo Opening browser at http://localhost:5173 ...
start http://localhost:5173

echo.
echo Both servers are running in separate console windows!
echo Keep those windows open while using the application.
echo ========================================================
