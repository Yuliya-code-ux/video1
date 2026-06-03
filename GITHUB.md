# Запуск через GitHub и ссылка на телефон

## Важно понять

| Где | Что хранится / работает |
|-----|-------------------------|
| **GitHub** | Только **исходный код** (как папка проекта в облаке) |
| **Render** (или другой хостинг) | **Работающее приложение** по ссылке `https://...` |

GitHub **не запускает** Python и OCR сам по себе.  
Схема: код на GitHub → хостинг **скачивает** его и **собирает** сайт → вы открываете **ссылку хостинга** на телефоне.

---

## Шаг 1. Аккаунт GitHub

1. Зайдите на [github.com](https://github.com) и войдите (или зарегистрируйтесь).
2. В **GitHub Desktop** войдите: **File → Options → Accounts → Sign in**.

---

## Шаг 2. Загрузить проект — через GitHub Desktop (рекомендуется)

Если у вас уже установлен **GitHub Desktop**, командная строка не нужна.

### 2.1. Добавить папку в GitHub Desktop

1. Откройте **GitHub Desktop**.
2. **File → Add local repository…** (или «Добавить локальный репозиторий»).
3. Укажите папку:
   ```
   c:\Users\1\Desktop\курсор\видео
   ```
4. Если напишет *«This directory does not appear to be a Git repository»* — нажмите **create a repository** / **создать репозиторий**:
   - **Name:** `video-document` (или любое имя)
   - **Git ignore:** None (в проекте уже есть `.gitignore`)
   - **Не ставьте** галочку «Initialize with README»
   - **Create repository**

### 2.2. Первый коммит

1. Слева список изменённых файлов (должны быть `app.py`, `static/`, `Dockerfile` и т.д.).
2. Внизу слева **Summary:** напишите, например: `Первый коммит`
3. Нажмите **Commit to main**.

### 2.3. Опубликовать на GitHub

1. Кнопка **Publish repository** (вверху).
2. **Name:** `video-document`
3. **Description:** по желанию
4. Включите **Keep this code private** — рекомендуется (только вы видите код).
5. **Publish repository**.

Готово: код на `https://github.com/ВАШ_ЛОГИН/video-document`

### 2.4. Дальнейшие правки

После изменений в проекте:

1. GitHub Desktop покажет изменённые файлы.
2. Summary → **Commit to main**.
3. **Push origin** (кнопка «Отправить» / стрелка вверх).

---

## Шаг 2 (альтернатива). Через PowerShell

Откройте **PowerShell** в папке проекта:

```powershell
cd "c:\Users\1\Desktop\курсор\видео"
```

Или запустите готовый скрипт:

```powershell
.\scripts\setup-github.ps1
```

### Вручную

```powershell
cd "c:\Users\1\Desktop\курсор\видео"

git init
git add .
git commit -m "Первый коммит: приложение видео и фото в документ"
```

На GitHub: **+ → New repository** → имя, например `video-document` → **без** README (он уже в проекте) → Create.

Подставьте **свой логин** вместо `ВАШ_ЛОГИН`:

```powershell
git branch -M main
git remote add origin https://github.com/ВАШ_ЛОГИН/video-document.git
git push -u origin main
```

При первом `push` GitHub попросит войти (логин + [Personal Access Token](https://github.com/settings/tokens) вместо пароля).

---

## Шаг 3. Запустить приложение в интернете (Render)

1. [render.com](https://render.com) → регистрация → **Sign in with GitHub**.
2. **New +** → **Blueprint**.
3. Выберите репозиторий `video-document` (или как назвали).
4. Render прочитает файл `render.yaml` из репозитория.
5. План сервиса: **Standard** (2 GB RAM) — обязательно для OCR.
6. В переменных найдите **ACCESS_PASSWORD** — задайте **свой пароль** (или сохраните сгенерированный из панели Render).
7. **Apply** → дождитесь сборки **15–25 минут** (первый раз долго).

Готово: ссылка вида  
`https://video-document-xxxx.onrender.com`

---

## Шаг 4. Телефон

1. Откройте ссылку Render в **Safari**.
2. Введите **пароль** (ACCESS_PASSWORD).
3. **Поделиться → На экран «Домой»** — ярлык.
4. Дальше работаете только с телефона по мобильному интернету.

---

## Обновление кода

После правок в проекте:

```powershell
git add .
git commit -m "Описание изменений"
git push
```

Render **сам пересоберёт** сайт (обычно 5–15 минут).

---

## Частые проблемы

| Проблема | Решение |
|----------|---------|
| Сборка падает по памяти | План **Standard 2 GB**, не Free |
| Сайт «спит» | На Free/дешёвых планах первый заход ждёт 30–60 сек |
| Забыли пароль | Render → сервис → **Environment** → `ACCESS_PASSWORD` |
| В репозитории лишнее | Проверьте `.gitignore` — `venv/`, `output/` не должны попадать в git |

---

## Безопасность

- Репозиторий лучше сделать **Private** (GitHub → Settings → Danger zone не нужен, при создании выберите Private).
- Пароль храните только в Render, не коммитьте `.env` в git.
- Файлы пользователей на сервере удаляются автоматически (см. `FILE_TTL_HOURS`).

---

## Альтернатива Render

Тот же репозиторий можно подключить к **Railway**, **Fly.io** или VPS с командой:

```bash
docker build -t video-doc .
docker run -p 8000:8000 -e DEPLOY_MODE=cloud -e ACCESS_PASSWORD=секрет video-doc
```

Для начала проще всего **Render + GitHub**.
