@echo off
cd /d "%~dp0"
set DEPLOY_MODE=cloud
set ACCESS_PASSWORD=тест-123
echo Локальный тест ОБЛАЧНОГО режима (с паролем: тест-123)
echo Откройте http://127.0.0.1:8000
call run.bat
