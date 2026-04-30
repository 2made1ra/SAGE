# CLAUDE.md

Документ описывает проект, его архитектуру и принципы для будущей работы Claude Code в этом репозитории.

## Назначение проекта

Одностраничное веб-приложение для извлечения структурированных данных из договоров (на русском языке) в форматах PDF и DOC/DOCX. Документы могут быть как с текстовым слоем, так и сканами. Извлечённые поля и саммари предлагается сохранить в локальную базу данных.

Проект задуман как прототип-основа для последующего внедрения в более крупный продукт, построенный по принципам Domain-Driven Design. Поэтому даже на этом этапе границы доменов и слои должны быть чёткими.

## Сценарий использования

1. Пользователь открывает SPA, выбирает файл (PDF / DOC / DOCX) и нажимает «Загрузить».
2. Backend нормализует входной файл к PDF (через LibreOffice `soffice` для DOC/DOCX).
3. Определяется тип PDF: текстовый слой или скан.
   - Текстовый PDF → прямое извлечение текста (pdfplumber / pypdf).
   - Скан → OCR через `pytesseract` (с предварительным рендером страниц в изображения).
4. Текст сохраняется постранично (Markdown или JSON со структурой `{page, text, blocks?}`) для передачи в LLM.
5. Текст прогоняется через локальный LLM (LM Studio, модель `google/gemma-4-e4b`, OpenAI-совместимый API в той же Wi-Fi сети) со строгой схемой Pydantic.
6. Параллельно (или последовательно) генерируется саммари. Для длинных документов — map-reduce: промежуточные summaries по чанкам/страницам → финальное саммари.
7. Frontend показывает извлечённые поля + саммари. Пользователь подтверждает и сохраняет результат в локальную БД (SQLite).

## Стек

- **Python 3.13**
- **FastAPI** — HTTP API
- **Pydantic v2** — валидация схем (вход/выход API, structured output LLM)
- **LibreOffice (`soffice`)** — конвертация DOC/DOCX → PDF
- **pytesseract + Tesseract** — OCR (русский язык: `rus`)
- **pdfplumber / pypdf** — извлечение текста из текстовых PDF
- **pdf2image / PyMuPDF (fitz)** — рендер страниц PDF в изображения для OCR
- **httpx** — клиент к LM Studio (OpenAI-совместимый эндпоинт `/v1/chat/completions`)
- **SQLite + SQLAlchemy** — локальное хранилище
- **Frontend**: React + TypeScript + Vite — простой SPA, один экран

## Поля извлечения (целевая схема)

Договоры всегда на русском, латиница в полях не ожидается (кроме номеров счетов / БИК).

```python
class ContractFields(BaseModel):
    document_type: str | None
    document_number: str | None
    document_date: str | None        # ISO YYYY-MM-DD при возможности
    supplier_name: str | None
    customer_name: str | None
    service_date: str | None
    amount: str | None               # строкой, чтобы не терять формат
    vat: str | None
    valid_until: str | None
    supplier_inn: str | None
    supplier_kpp: str | None
    supplier_bik: str | None
    supplier_account: str | None
    customer_inn: str | None
    customer_kpp: str | None
    customer_bik: str | None
    customer_account: str | None
    summary: str | None
```

Все поля опциональны: если LLM не нашёл значение — `null`. Pydantic-валидация обязательна; при ошибке делаем 1 повтор с уточняющим промптом, потом fallback (возвращаем что есть с пометкой `partial=true`).

## Архитектура (DDD-ready)

Проект разделён на слои так, чтобы домен можно было перенести в большую систему без переписывания.

```
bob/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app, роуты
│   │   ├── api/                    # presentation layer (HTTP)
│   │   │   └── v1/
│   │   │       ├── documents.py    # POST /documents (upload), POST /documents/{id}/save
│   │   │       └── schemas.py      # Pydantic DTO для API
│   │   ├── domain/                 # ядро, без зависимостей от FastAPI/БД
│   │   │   ├── contract/
│   │   │   │   ├── models.py       # ContractFields, ExtractionResult
│   │   │   │   └── services.py     # доменные сервисы (правила, нормализация)
│   │   │   └── document/
│   │   │       ├── models.py       # Document, Page, DocumentKind (TEXT/SCAN)
│   │   │       └── services.py
│   │   ├── application/            # use-cases / orchestration
│   │   │   ├── extract_contract.py # пайплайн: convert → detect → extract → llm → validate
│   │   │   └── summarize.py        # map-reduce саммари
│   │   ├── infrastructure/         # внешние интеграции
│   │   │   ├── conversion/
│   │   │   │   └── libreoffice.py  # soffice wrapper (DOC/DOCX → PDF)
│   │   │   ├── pdf/
│   │   │   │   ├── detector.py     # текстовый PDF vs скан
│   │   │   │   ├── text_extractor.py
│   │   │   │   └── ocr.py          # pytesseract pipeline
│   │   │   ├── llm/
│   │   │   │   ├── client.py       # httpx клиент к LM Studio
│   │   │   │   └── prompts.py      # промпты (extract / summarize / reduce)
│   │   │   └── persistence/
│   │   │       ├── db.py           # SQLAlchemy engine/session
│   │   │       ├── models.py       # ORM модели
│   │   │       └── repositories.py # ContractRepository
│   │   ├── config.py               # настройки (env): LM Studio URL, модель, пути
│   │   └── logging.py
│   ├── tests/
│   ├── pyproject.toml
│   └── README.md
├── frontend/
│   ├── src/
│   │   ├── App.tsx                 # одна страница: upload → результат → save
│   │   ├── api.ts                  # типизированный клиент к backend
│   │   └── types.ts                # типы, зеркалящие Pydantic-схемы
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── test_files/                     # примеры реальных договоров (PDF/DOCX)
├── data/                           # локальная БД и временные файлы (gitignore)
└── CLAUDE.md
```

Принципы:

- `domain/` ничего не знает о FastAPI, SQLAlchemy, httpx — только Pydantic-модели и чистые сервисы.
- `application/` оркеструет use-case'ы, принимает зависимости через интерфейсы (Protocol).
- `infrastructure/` реализует интерфейсы (LLM-клиент, PDF-парсер, репозиторий).
- `api/` — тонкий слой: парсит запрос, вызывает use-case, отдаёт DTO.

## Пайплайн извлечения

1. **Ingest**: файл → если DOC/DOCX → `soffice --headless --convert-to pdf` → PDF.
2. **Classify**: пройти первые N страниц `pdfplumber`/PyMuPDF; если суммарная длина текста ниже порога (≈ 50 символов на страницу) → считаем сканом.
3. **Extract text**:
   - Текстовый PDF → постраничный текст с сохранением порядка блоков.
   - Скан → рендер страницы 300 DPI → `pytesseract.image_to_string(lang="rus")`.
4. **Persist intermediate**: список `Page{number, text}` → сериализуется в JSON (или Markdown) и используется как вход LLM.
5. **LLM extract**: один запрос на короткие документы; для длинных — чанки по страницам, частичные ответы мерджатся (приоритет — непустое значение).
6. **LLM summary**: map-reduce. Per-page summary → финальное саммари из конкатенации page-summaries.
7. **Validate**: Pydantic парсит JSON от LLM. При ошибке → 1 ретрай с системным сообщением «верни ровно JSON по схеме».
8. **Return**: `ExtractionResult{ fields: ContractFields, summary: str, partial: bool, source_pages: int }`.

## LLM (LM Studio)

- Эндпоинт: `POST {LM_STUDIO_URL}/v1/chat/completions`, формат OpenAI Chat Completions.
- Модель: `google/gemma-4-e4b` (имя из настроек, не хардкодить).
- Используем `response_format={"type": "json_object"}` если поддерживается; иначе — жёсткий промпт «верни только JSON».
- Промпт системный: «Ты извлекаешь поля из российских договоров. Отвечай только JSON по заданной схеме. Если поле не найдено — `null`. Не выдумывай.»
- Промпт пользователя содержит схему (как в этом файле) и текст документа.
- Таймауты длинные (локальная модель, может быть медленно).

## API (черновик)

- `POST /api/v1/documents/upload` — multipart, поле `file`. Возвращает `ExtractionResult` + `document_id` (временный, в памяти/кэше).
- `POST /api/v1/documents/{id}/save` — body: подтверждённые/отредактированные поля. Сохраняет в SQLite.
- `GET /api/v1/documents` — список сохранённых (опционально, для истории).
- `GET /healthz` — пинг + проверка доступности LM Studio.

## Frontend

- Один экран: dropzone/инпут файла → кнопка «Загрузить» → лоадер → форма с заполненными полями (редактируемая) + саммари → кнопка «Сохранить».
- Без роутера, без state-менеджеров. `fetch` или `axios`, типы в `types.ts` совпадают с Pydantic-схемами.
- Vite dev server проксирует `/api` на backend.

## Конфигурация (env)

```
LM_STUDIO_URL=http://192.168.x.x:1234
LM_STUDIO_MODEL=google/gemma-4-e4b
LM_STUDIO_TIMEOUT=300
TESSERACT_LANG=rus
SOFFICE_BIN=/Applications/LibreOffice.app/Contents/MacOS/soffice
DB_PATH=./data/bob.sqlite
DATA_DIR=./data
```

## Принципы для Claude при работе с этим репозиторием

- Соблюдать слоистость: не тащить FastAPI/SQLAlchemy в `domain/`.
- Pydantic — единый источник правды для схем; типы фронта генерятся/копируются из них.
- Все поля извлечения опциональны; никогда не выдумывать значения, если LLM их не вернул.
- Не добавлять фичи сверх ТЗ (история, аутентификация, фоновые задачи) — этот проект остаётся прототипом-основой.
- Тексты документов — на русском; в OCR и промптах всегда указывать язык `ru`.
- Логи без содержимого документов (могут быть персональные данные).
