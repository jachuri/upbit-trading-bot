@echo off
chcp 65001 >nul
echo Starting Upbit Trading Bot Servers...
echo ===========================================

REM Clean existing Python/Node processes
echo Cleaning existing server processes...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im node.exe >nul 2>&1
timeout /t 2 >nul

echo Process cleanup completed!

REM Start backend server
echo Starting backend server... (Port: 8000)
cd backend
start "Upbit Backend" cmd /k "python main.py"
cd ..

REM Wait for backend server
echo Waiting for backend server...
timeout /t 5 >nul

REM Start frontend server
echo Starting frontend server... (Port: 5173)
cd frontend
start "Upbit Frontend" cmd /k "npm run dev"
cd ..

REM Wait for frontend server
echo Waiting for frontend server...
timeout /t 8 >nul

REM Open Chrome
echo Opening frontend in Chrome browser...
start chrome http://localhost:5173

echo.
echo Server startup completed!
echo Backend: http://localhost:8000
echo API Docs: http://localhost:8000/api/docs
echo Frontend: http://localhost:5173
echo.
echo Servers are running in background.
echo Close terminal windows or press Ctrl+C to stop.
echo.
pause