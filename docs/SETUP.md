# Запуск и развёртывание SAGE

## Docker (рекомендуется)

Все системные зависимости (tesseract, libreoffice, python) устанавливаются **внутри контейнера**.

### Предварительные требования

- Docker
- Docker Compose
- Запущенный LM Studio с моделью `google/gemma-4-e4b` (на другой машине или локально)

### Шаги

1. **Скопируй и отредактируй конфигурацию**:

```bash
cp backend/.env.example backend/.env
```

Отредактируй `LM_STUDIO_URL`:

```env
# Если LM Studio на той же машине (macOS/Windows):
LM_STUDIO_URL=http://host.docker.internal:1234

# Если LM Studio в локальной сети:
LM_STUDIO_URL=http://192.168.1.100:1234  # Замени на реальный IP
```

2. **Собери и подними контейнеры**:

```bash
docker compose up --build
```

При первом запуске образы будут собраны (займёт пару минут). Последующие запуски будут быстрее.

3. **Проверь здоровье приложения**:

```bash
curl http://localhost:8000/healthz
```

Ответ:

```json
{
  "status": "ok",
  "lm_studio": true,
  "tesseract": true,
  "libreoffice": true
}
```

### Использование

- **Frontend**: http://localhost:5173 (React SPA)
- **Backend API**: http://localhost:8000 (FastAPI)
- **API docs (Swagger)**: http://localhost:8000/docs

### Логи

```bash
# Все логи
docker compose logs

# Только backend
docker compose logs -f backend

# Только frontend
docker compose logs -f frontend
```

### Остановка

```bash
docker compose down
```

**Важно**: данные (SQLite, временные файлы) хранятся в `./data/` на хосте и сохраняются между перезапусками. Контейнеры скачиваются через volume-монтирование исходного кода, поэтому hot-reload работает без пересборки.

---

## Локальный запуск (без Docker)

### macOS

#### 1. Системные зависимости

```bash
# Tesseract (для OCR)
brew install tesseract tesseract-lang

# Проверь, что русский язык установлен
tesseract --list-langs | grep rus
# Вывод должен включать "rus"

# LibreOffice (для конвертации DOC/DOCX → PDF)
brew install --cask libreoffice

# Проверь путь к soffice
/Applications/LibreOffice.app/Contents/MacOS/soffice --version
# Вывод: LibreOffice 7.x.x.x
```

#### 2. Backend

```bash
cd backend

# Установи зависимости (uv — быстрый менеджер Python)
uv sync
# Или если используешь pip:
# python -m venv .venv
# source .venv/bin/activate
# pip install -r requirements.txt

# Скопируй и отредактируй конфигурацию
cp .env.example .env
```

Отредактируй `backend/.env`:

```env
# Основная конфигурация
LM_STUDIO_URL=http://localhost:1234
LM_STUDIO_MODEL=google/gemma-4-e4b
LM_STUDIO_TIMEOUT=300

# Пути (обычно правильные по умолчанию)
SOFFICE_BIN=/Applications/LibreOffice.app/Contents/MacOS/soffice
TESSERACT_LANG=rus+eng

# OCR качество и пороги
OCR_DPI=300
TEXT_PDF_MIN_CHARS_PER_PAGE=50

# Chunking для больших документов
LLM_PAGE_CHUNK_SIZE=6

# Локальное хранилище
DB_PATH=./data/bob.sqlite
DATA_DIR=./data
```

**Запусти backend**:

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Или без `uv`:

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Вывод:

```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Reload enabled
```

#### 3. LM Studio

1. Скачай [LM Studio](https://lmstudio.ai/)
2. Загрузи модель `google/gemma-4-e4b` (вкладка "Discover")
3. Перейди на вкладку "Developer" → "Server"
4. Нажми "Start Server"
5. Запомни URL и порт (обычно `http://localhost:1234`)
6. Убедись, что `LM_STUDIO_URL` в `backend/.env` совпадает

**Проверка**:

```bash
curl http://localhost:8000/healthz
```

Должны быть все `true`:

```json
{
  "status": "ok",
  "lm_studio": true,
  "tesseract": true,
  "libreoffice": true
}
```

#### 4. Frontend

В отдельном терминале:

```bash
cd frontend

# Установи зависимости
npm install

# Запусти dev-сервер
npm run dev
```

Вывод:

```
VITE v4.x.x build ...
➜ Local: http://localhost:5173/
```

Открой http://localhost:5173 в браузере.

---

### Linux (Ubuntu/Debian)

Аналогично macOS, но команды установки других:

```bash
# Tesseract
sudo apt-get install tesseract-ocr tesseract-ocr-rus

# LibreOffice
sudo apt-get install libreoffice

# Путь к soffice
which soffice  # Обычно /usr/bin/soffice
```

В `backend/.env`:

```env
SOFFICE_BIN=/usr/bin/soffice
```

Остальное как на macOS.

---

### Windows

Не рекомендуется из-за сложности установки tesseract и libreoffice. **Используй Docker.**

Если всё же хочешь локально:

1. Установи [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) (вари exe)
2. Установи [LibreOffice](https://www.libreoffice.org/download/)
3. Путь в `backend/.env`:

```env
SOFFICE_BIN=C:\Program Files\LibreOffice\program\soffice.exe
TESSERACT_LANG=rus+eng
```

4. Python 3.13 через python.org или conda
5. Для tesseract: после установки нужно добавить его в PATH или указать полный путь

Проще с Docker.

---

## Проверка здоровья приложения

После запуска (Docker или локально):

```bash
curl -s http://localhost:8000/healthz | jq .
```

Ответ должен быть:

```json
{
  "status": "ok",
  "lm_studio": true,
  "tesseract": true,
  "libreoffice": true
}
```

Если какое-то `false` — смотри логи и проверь конфигурацию.

---

## Тестирование

### На примере тестового файла

В папке `test_files/` есть примеры договоров.

1. Открой http://localhost:5173
2. Выбери файл из `test_files/`
3. Нажми "Загрузить"
4. Дождись обработки (обычно 10-30 секунд в зависимости от размера и модели)
5. Проверь заполненные поля + резюме
6. Отредактируй при необходимости
7. Нажми "Сохранить" → запись уйдёт в `./data/bob.sqlite`

### Backend API (curl)

```bash
# 1. Загрузить и извлечь
curl -X POST -F "file=@path/to/contract.pdf" \
  http://localhost:8000/api/v1/documents/upload

# Ответ:
# {
#   "fields": { "document_type": "Договор", ... },
#   "summary": "Договор поставки оборудования...",
#   "partial": false,
#   "source_pages": 5,
#   "document_id": "uuid-..."
# }

# 2. Сохранить результат
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "fields": { "document_type": "Договор", ... },
    "summary": "..."
  }' \
  http://localhost:8000/api/v1/documents/{document_id}/save
```

---

## Производственное развёртывание

Для production:

1. **Используй Docker** с Kubernetes или Docker Swarm
2. **Установи SSL/TLS** (reverse proxy: nginx, traefik)
3. **Используй внешнюю БД** (PostgreSQL вместо SQLite, если нужна масштабируемость)
4. **Кэширование** (Redis для результатов LLM, если много повторных запросов)
5. **Мониторинг** (Prometheus/Grafana, логи в ELK/Loki)
6. **LLM сервер** — развернуть LM Studio на выделенной машине или использовать OpenAI API (требует изменения в `infrastructure/llm/client.py`)

Но на текущем этапе SAGE — это **прототип**, поэтому Docker на локальной машине достаточно.

---

## Решение проблем

### LM Studio не доступен

**Ошибка**: `lm_studio: false` в `/healthz`

**Решение**:
1. Убедись, что LM Studio запущена
2. Проверь URL в `backend/.env`
3. Если LM Studio на другой машине, убедись в доступности по сети:
   ```bash
   curl http://<ip>:1234/v1/models
   ```
4. Проверь логи backend:
   ```bash
   docker compose logs backend | grep -i lm_studio
   ```

### Tesseract не найден

**Ошибка**: `tesseract: false` в `/healthz` или сканы не обрабатываются

**Решение**:
1. Проверь, что tesseract установлен:
   ```bash
   which tesseract  # или на Windows: where tesseract
   ```
2. Если установлен, проверь путь в `backend/.env` (если нужен полный путь)
3. Проверь язык:
   ```bash
   tesseract --list-langs | grep rus
   ```

### LibreOffice не работает

**Ошибка**: DOC/DOCX файлы не конвертируются в PDF

**Решение**:
1. Проверь путь к `soffice` в `backend/.env`
2. Тестируй вручную:
   ```bash
   /path/to/soffice --headless --convert-to pdf test.docx
   ```

### Порт занят

**Ошибка**: `Address already in use`

**Решение**:
```bash
# Найди процесс, занимающий порт (macOS/Linux)
lsof -i :8000

# Убей процесс (если это старый instance)
kill -9 <PID>

# Или используй другой порт:
uv run uvicorn app.main:app --reload --port 8001
```

---

## Следующие шаги

- [Конфигурация и настройки](CONFIGURATION.md) — тонкая настройка LLM, OCR, пороги
- [Архитектура](ARCHITECTURE.md) — как расширять проект
