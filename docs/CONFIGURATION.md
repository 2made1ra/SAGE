# Конфигурация и настройки SAGE

## Обзор

Все настройки хранятся в `backend/.env`. Каждая переменная контролирует аспект работы LLM, OCR, конвертации или хранилища.

Пример полного `.env`:

```env
# ===== LM STUDIO =====
LM_STUDIO_URL=http://localhost:1234
LM_STUDIO_MODEL=google/gemma-4-e4b
LM_STUDIO_TIMEOUT=300

# ===== OCR (Tesseract) =====
TESSERACT_LANG=rus+eng
OCR_DPI=300
TEXT_PDF_MIN_CHARS_PER_PAGE=50

# ===== CONVERSION (LibreOffice) =====
SOFFICE_BIN=/Applications/LibreOffice.app/Contents/MacOS/soffice

# ===== CHUNKING =====
LLM_PAGE_CHUNK_SIZE=6

# ===== DATABASE & DATA =====
DB_PATH=./data/bob.sqlite
DATA_DIR=./data

# ===== LOGGING (опционально) =====
LOG_LEVEL=INFO
```

## Переменные окружения

### LM Studio

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `LM_STUDIO_URL` | `http://localhost:1234` | Базовый URL сервера LM Studio. Если LM Studio на другой машине, замени на её IP (например, `http://192.168.1.100:1234`) |
| `LM_STUDIO_MODEL` | `google/gemma-4-e4b` | ID модели в LM Studio. Должна быть загружена и готова к использованию |
| `LM_STUDIO_TIMEOUT` | `300` | Таймаут запроса к LLM в секундах. Увеличь для больших документов или медленных машин (например, `600` для 10 минут) |

**Примеры**:

```env
# Локально на Mac
LM_STUDIO_URL=http://localhost:1234

# Локально в Docker
LM_STUDIO_URL=http://host.docker.internal:1234

# В локальной сети
LM_STUDIO_URL=http://192.168.1.50:1234

# Другой порт
LM_STUDIO_URL=http://localhost:8888
LM_STUDIO_MODEL=mistral-7b  # Другая модель

# Большой таймаут для мощных документов
LM_STUDIO_TIMEOUT=600
```

### OCR (Tesseract)

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `TESSERACT_LANG` | `rus+eng` | Языки для OCR. Формат: язык1+язык2+... Поддерживаемые: `rus` (русский), `eng` (английский), `fra` (французский) и другие. Учти: чем больше языков, тем медленнее OCR |
| `OCR_DPI` | `300` | DPI (точки на дюйм) при рендере PDF в изображение для OCR. Выше DPI = выше качество, но медленнее. Минимум `150` для читаемости, максимум `600` для очень мелкого текста |
| `TEXT_PDF_MIN_CHARS_PER_PAGE` | `50` | Порог для классификации PDF. Если среднее количество символов на странице ниже этого значения, PDF считается сканом. Снизь, если сканы классифицируются как текстовые |

**Примеры**:

```env
# Только русский (быстро)
TESSERACT_LANG=rus

# Русский и английский
TESSERACT_LANG=rus+eng

# Для мелкого текста на скане
OCR_DPI=600
TEXT_PDF_MIN_CHARS_PER_PAGE=30

# Для печатных документов среднего качества
OCR_DPI=300
TEXT_PDF_MIN_CHARS_PER_PAGE=100

# Для очень плохих сканов
OCR_DPI=150  # Быстро, но может быть ошибки
TEXT_PDF_MIN_CHARS_PER_PAGE=30
```

**Рекомендации**:

- **Качество**: `OCR_DPI=300` — хороший баланс между скоростью и качеством
- **Только русские документы**: `TESSERACT_LANG=rus` — в 2-3 раза быстрее
- **Классификация ошибается**: снизь `TEXT_PDF_MIN_CHARS_PER_PAGE` на 50%, например с 50 на 25

### Конвертация (LibreOffice)

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `SOFFICE_BIN` | `/Applications/LibreOffice.app/Contents/MacOS/soffice` (macOS) | Полный путь к `soffice` бинарнику. Нужна для конвертации DOC/DOCX → PDF. В Docker уже установлена |

**Примеры**:

```env
# macOS (по умолчанию)
SOFFICE_BIN=/Applications/LibreOffice.app/Contents/MacOS/soffice

# Linux
SOFFICE_BIN=/usr/bin/soffice

# Windows (в Docker)
SOFFICE_BIN=soffice
```

### Chunking для больших документов

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `LLM_PAGE_CHUNK_SIZE` | `6` | Размер чанка в страницах. Для документов больше N страниц текст будет разделён на чанки, каждый пройдёт через LLM отдельно, результаты затем мерджатся. Больший chunk = меньше запросов, но может быть медленнее |

**Как это работает**:

1. Документ на 20 страниц с `LLM_PAGE_CHUNK_SIZE=6` → 4 чанка: [1-6], [7-12], [13-18], [19-20]
2. Каждый чанк отправляется в LLM отдельно
3. Поля мерджатся: если field найдено в чанке 1, используется оно; если нет, ищется в чанке 2 и т.д.
4. Резюме генерируется через map-reduce: summary каждого чанка → финальное резюме из всех summaries

**Примеры**:

```env
# Маленькие документы (до 10 страниц) — один chunk
LLM_PAGE_CHUNK_SIZE=20

# Средние документы (10-50 страниц) — 2-3 чанка
LLM_PAGE_CHUNK_SIZE=6  # По умолчанию

# Большие документы (50+ страниц) — много чанков, но быстрее
LLM_PAGE_CHUNK_SIZE=3

# Агрессивное chunking для очень больших документов
LLM_PAGE_CHUNK_SIZE=2
```

### База данных и хранилище

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `DB_PATH` | `./data/bob.sqlite` | Путь к SQLite файлу. Если директория не существует, она будет создана автоматически |
| `DATA_DIR` | `./data` | Директория для временных файлов (PDF, изображения для OCR и т.д.) |

**Примеры**:

```env
# Локальное хранилище (по умолчанию)
DB_PATH=./data/bob.sqlite
DATA_DIR=./data

# Другой путь (например, на отдельном диске)
DB_PATH=/mnt/data/sage.sqlite
DATA_DIR=/mnt/data

# В Docker (не меняй, используется volume)
DB_PATH=/app/data/bob.sqlite
DATA_DIR=/app/data
```

### Логирование (опционально)

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `LOG_LEVEL` | `INFO` | Уровень логирования. Варианты: `DEBUG` (подробно), `INFO` (информация), `WARNING` (предупреждения), `ERROR` (ошибки) |

**Примеры**:

```env
# Продакшен
LOG_LEVEL=INFO

# Разработка (много деталей)
LOG_LEVEL=DEBUG

# Только ошибки
LOG_LEVEL=ERROR
```

---

## Тонкая настройка извлечения

### Сценарий 1: Документы часто ошибочно классифицируются как текстовые вместо сканов

**Проблема**: документ — это скан, но система думает, что это текстовый PDF, поэтому не применяет OCR.

**Решение**:

```env
# Снизь порог
TEXT_PDF_MIN_CHARS_PER_PAGE=25

# Или проверь первые страницы вручную
# Если первая страница — скан, а вторая — текст, значит гибридный PDF
```

### Сценарий 2: OCR работает медленно

**Проблема**: обработка сканов занимает слишком долго.

**Решение**:

```env
# Снизь DPI (качество ↓, скорость ↑)
OCR_DPI=150

# Снизь количество языков
TESSERACT_LANG=rus  # Было: rus+eng

# Или используй более простую модель LM Studio
LM_STUDIO_MODEL=mistral-7b  # Быстрее, чем gemma-4
LM_STUDIO_TIMEOUT=180
```

### Сценарий 3: LLM часто возвращает невалидный JSON

**Проблема**: система часто фолбэчит на `partial=true`.

**Решение**:

```env
# Увеличь таймаут (моделе нужно больше времени)
LM_STUDIO_TIMEOUT=600

# Или смени модель на более точную
LM_STUDIO_MODEL=google/gemma-7b-it  # Более мощная
```

Если проблема остаётся, смотри логи:

```bash
docker compose logs backend | grep -i "validation\|json\|error"
```

### Сценарий 4: Много коротких документов

**Проблема**: чанкирование замедляет обработку.

**Решение**:

```env
# Увеличь chunk size (меньше запросов к LLM)
LLM_PAGE_CHUNK_SIZE=20
```

### Сценарий 5: Иностранные документы (не только русский)

**Проблема**: в документе английский, французский, испанский и т.д.

**Решение**:

```env
# Добавь языки
TESSERACT_LANG=rus+eng+fra+deu+spa

# Учти: это замедлит OCR в 2-3 раза
# Предпочтительнее: если документ на конкретном языке, используй этот язык
```

---

## Рекомендуемые профили конфигураций

### 🚀 Высокая скорость (production)

```env
LM_STUDIO_URL=http://llm-server:1234
LM_STUDIO_MODEL=google/gemma-4-e4b
LM_STUDIO_TIMEOUT=180

TESSERACT_LANG=rus
OCR_DPI=200
TEXT_PDF_MIN_CHARS_PER_PAGE=75
LLM_PAGE_CHUNK_SIZE=8

DB_PATH=/data/sage.sqlite
DATA_DIR=/data
LOG_LEVEL=INFO
```

**Для**: большое количество документов, ограниченные ресурсы.

### 🎯 Сбалансированный (по умолчанию)

```env
LM_STUDIO_URL=http://localhost:1234
LM_STUDIO_MODEL=google/gemma-4-e4b
LM_STUDIO_TIMEOUT=300

TESSERACT_LANG=rus+eng
OCR_DPI=300
TEXT_PDF_MIN_CHARS_PER_PAGE=50
LLM_PAGE_CHUNK_SIZE=6

DB_PATH=./data/bob.sqlite
DATA_DIR=./data
LOG_LEVEL=INFO
```

**Для**: разработка, тестирование, небольшие объёмы.

### 🔬 Высокое качество (development)

```env
LM_STUDIO_URL=http://localhost:1234
LM_STUDIO_MODEL=google/gemma-7b-it
LM_STUDIO_TIMEOUT=600

TESSERACT_LANG=rus+eng+fra+deu
OCR_DPI=400
TEXT_PDF_MIN_CHARS_PER_PAGE=25
LLM_PAGE_CHUNK_SIZE=4

DB_PATH=./data/bob.sqlite
DATA_DIR=./data
LOG_LEVEL=DEBUG
```

**Для**: отладка, сложные документы, мало ограничений на время.

---

## Переменные среды vs файл .env

Приоритет:

1. **Переменные окружения системы** (самый высокий)
2. **Переменные в `.env`**
3. **Значения по умолчанию в коде**

Если переменная установлена в системе, она переопределит `.env`:

```bash
# Переопределить одну переменную для одного запуска
LM_STUDIO_TIMEOUT=600 uv run uvicorn app.main:app --reload

# Или в Docker
docker compose run -e LM_STUDIO_TIMEOUT=600 backend
```

---

## Примеры реальных настроек

### Для Mac с M1/M2 (мощный локальный LLM)

```env
LM_STUDIO_URL=http://localhost:1234
LM_STUDIO_MODEL=google/gemma-4-e4b
LM_STUDIO_TIMEOUT=300

TESSERACT_LANG=rus+eng
OCR_DPI=300
TEXT_PDF_MIN_CHARS_PER_PAGE=50
LLM_PAGE_CHUNK_SIZE=6

SOFFICE_BIN=/Applications/LibreOffice.app/Contents/MacOS/soffice
DB_PATH=./data/bob.sqlite
DATA_DIR=./data
```

### Для слабого сервера (Raspberry Pi, вспомогательный VPS)

```env
LM_STUDIO_URL=http://main-server:1234  # LLM на основном сервере
LM_STUDIO_MODEL=google/gemma-4-e4b
LM_STUDIO_TIMEOUT=600  # Больше времени на ожидание

TESSERACT_LANG=rus  # Только русский
OCR_DPI=150  # Быстро
TEXT_PDF_MIN_CHARS_PER_PAGE=100  # Не рискуем на плохой классификацией
LLM_PAGE_CHUNK_SIZE=10  # Меньше запросов

DB_PATH=/data/sage.sqlite
DATA_DIR=/data
LOG_LEVEL=WARNING  # Меньше логов
```

### Для конвейера обработки (batch processing)

```env
LM_STUDIO_URL=http://llm-gpu:1234
LM_STUDIO_MODEL=mistral-7b  # Более быстрая модель
LM_STUDIO_TIMEOUT=180

TESSERACT_LANG=rus
OCR_DPI=200
TEXT_PDF_MIN_CHARS_PER_PAGE=75
LLM_PAGE_CHUNK_SIZE=8  # Баланс между скоростью и качеством

DB_PATH=postgresql://user:pass@db-server/sage  # Внешняя БД
DATA_DIR=/shared-storage/sage-data
LOG_LEVEL=INFO
```

---

## Мониторинг и отладка

### Проверка текущих настроек

```bash
# При запуске backend выводит конфигурацию
docker compose logs backend | grep -A 20 "Configuration"

# Или через API
curl http://localhost:8000/config  # Если эндпоинт реализован
```

### Логи по компонентам

```bash
# LLM запросы
docker compose logs backend | grep -i "llm\|gemma\|api"

# OCR
docker compose logs backend | grep -i "tesseract\|ocr"

# Конвертация
docker compose logs backend | grep -i "libreoffice\|soffice"
```

### Профилирование

Если нужно узнать, на что уходит время:

```bash
# Включить DEBUG логирование
LOG_LEVEL=DEBUG docker compose up backend

# Смотреть логи с временными метками
docker compose logs -t backend
```

---

## Следующие шаги

- [Запуск и развёртывание](SETUP.md) — как поднять приложение
- [Архитектура](ARCHITECTURE.md) — как расширять проект
