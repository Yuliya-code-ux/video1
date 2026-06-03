@echo off
cd /d "%~dp0"
if not defined DEPLOY_MODE set DEPLOY_MODE=local
if not exist "venv\Scripts\python.exe" (
  echo Создание виртуального окружения...
  py -m venv venv
  call venv\Scripts\activate.bat
  pip install -r requirements.txt
) else (
  call venv\Scripts\activate.bat
)
if not exist "static\icons\apple-touch-icon.png" (
  echo Создание иконки для ярлыка iPhone...
  py scripts\generate_icons.py
)
echo.
echo  Локальный режим (Wi-Fi + ПК). Для облака см. README.md
echo  http://127.0.0.1:8000
echo.
py app.py
pause
