"""Настройки из переменных окружения (облако и локальный запуск)."""

import os

APP_DIR = os.path.dirname(os.path.abspath(__file__))

# cloud | local
DEPLOY_MODE = os.getenv("DEPLOY_MODE", "local").lower()

# Пароль для доступа (обязательно в облаке). Пусто = без пароля (только для теста дома).
ACCESS_PASSWORD = os.getenv("ACCESS_PASSWORD", "").strip()

PORT = int(os.getenv("PORT", "8000"))
HOST = os.getenv("HOST", "0.0.0.0")

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "200" if DEPLOY_MODE == "cloud" else "500"))
FILE_TTL_HOURS = float(os.getenv("FILE_TTL_HOURS", "2"))
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")

# После обработки удалить файлы через N минут (скачать успели)
RESULT_TTL_MINUTES = int(os.getenv("RESULT_TTL_MINUTES", "60"))
