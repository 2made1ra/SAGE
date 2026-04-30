# Архитектура SAGE

## Принципы

Проект построен с использованием **Domain-Driven Design (DDD)** и архитектуры чистого кода, что позволяет:

- Легко переносить домен в более крупные системы без переписывания
- Четко разделять ответственность между слоями
- Тестировать бизнес-логику независимо от фреймворков
- Масштабировать и добавлять новые интеграции без влияния на ядро

## Структура проекта

```
SAGE/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, инициализация
│   │   ├── api/                       # Presentation Layer (HTTP)
│   │   │   └── v1/
│   │   │       ├── documents.py       # Роуты: upload, save
│   │   │       └── schemas.py         # Pydantic DTO для API
│   │   ├── domain/                    # Domain Layer (бизнес-логика)
│   │   │   ├── contract/
│   │   │   │   ├── models.py          # ContractFields, ExtractionResult
│   │   │   │   └── services.py        # Доменные сервисы (валидация, нормализация)
│   │   │   └── document/
│   │   │       ├── models.py          # Document, Page, DocumentKind
│   │   │       └── services.py        # Документные сервисы
│   │   ├── application/               # Application Layer (use-cases)
│   │   │   ├── extract_contract.py    # Пайплайн: convert → classify → extract → llm
│   │   │   └── summarize.py           # Map-reduce резюме
│   │   ├── infrastructure/            # Infrastructure Layer (внешние сервисы)
│   │   │   ├── conversion/
│   │   │   │   └── libreoffice.py     # soffice wrapper (DOC/DOCX → PDF)
│   │   │   ├── pdf/
│   │   │   │   ├── detector.py        # Классификация: текстовый vs скан
│   │   │   │   ├── text_extractor.py  # pdfplumber, PyMuPDF
│   │   │   │   └── ocr.py             # pytesseract pipeline
│   │   │   ├── llm/
│   │   │   │   ├── client.py          # httpx клиент к LM Studio
│   │   │   │   └── prompts.py         # Шаблоны промптов
│   │   │   └── persistence/
│   │   │       ├── db.py              # SQLAlchemy engine
│   │   │       ├── models.py          # ORM-модели
│   │   │       └── repositories.py    # ContractRepository, DocumentRepository
│   │   ├── config.py                  # Конфигурация (env → settings)
│   │   └── logging.py                 # Логирование
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx                    # Главный компонент
│   │   ├── api.ts                     # Типизированный HTTP-клиент
│   │   ├── types.ts                   # TypeScript типы (mirror Pydantic)
│   │   └── components/                # React компоненты
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
│
├── data/                              # SQLite БД, временные файлы (gitignored)
├── test_files/                        # Примеры договоров для тестирования
└── docs/
    ├── ARCHITECTURE.md                # Этот файл
    ├── SETUP.md                       # Запуск и развёртывание
    └── CONFIGURATION.md               # Переменные окружения и настройки
```

## Слои приложения

### 1. Domain Layer (`domain/`)

**Ответственность**: бизнес-логика, независимая от любых фреймворков.

- `domain/contract/models.py` — **ContractFields** (все 18 полей), **ExtractionResult** (поля + резюме + метаданные)
- `domain/contract/services.py` — нормализация, валидация, слияние partial-результатов
- `domain/document/models.py` — **Document** (метаданные файла), **Page** (текст страницы), **DocumentKind** (TEXT_PDF vs SCANNED_PDF)

**Ключевое правило**: этот слой ничего не знает о FastAPI, SQLAlchemy, requests — только Pydantic и чистые функции.

### 2. Application Layer (`application/`)

**Ответственность**: оркестрация use-cases, координация между доменом и инфраструктурой.

- `extract_contract.py` — главный пайплайн:
  1. Загрузка файла
  2. Конвертация (DOC/DOCX → PDF)
  3. Классификация (текстовый vs скан)
  4. Извлечение текста или OCR
  5. Отправка в LLM с чанкированием (для длинных документов)
  6. Валидация Pydantic-схемы
  7. Возврат **ExtractionResult**

- `summarize.py` — генерация резюме:
  - Для коротких документов: один запрос в LLM
  - Для длинных: map-phase (резюме по страницам) → reduce-phase (финальное резюме)

**Зависимости принимаются через Protocol** (интерфейсы, не конкретные классы):

```python
from typing import Protocol

class LLMClient(Protocol):
    def extract_fields(self, text: str, schema: str) -> dict: ...

def extract_contract(
    file_bytes: bytes,
    pdf_extractor: PDFExtractor,  # Protocol
    llm_client: LLMClient,        # Protocol
    db_repository: ContractRepository,  # Protocol
) -> ExtractionResult:
    ...
```

Это позволяет легко подменять реализации при тестировании.

### 3. Infrastructure Layer (`infrastructure/`)

**Ответственность**: реализация интерфейсов, интеграция с внешними сервисами.

- **conversion/libreoffice.py** — wrapper для `soffice --headless --convert-to pdf`
- **pdf/detector.py** — классификация PDF (текстовый слой vs скан) через pdfplumber/PyMuPDF
- **pdf/text_extractor.py** — PostExtractionTextExtractor (pdfplumber, PyMuPDF)
- **pdf/ocr.py** — OCRExtractor (pytesseract, pdf2image, PyMuPDF для рендера)
- **llm/client.py** — LMStudioClient (httpx, OpenAI-совместимый API)
- **llm/prompts.py** — шаблоны промптов (extract, summarize, reduce)
- **persistence/db.py** — SQLAlchemy engine, session factory
- **persistence/models.py** — ORM-модели (ContractORM, DocumentORM, PageORM)
- **persistence/repositories.py** — ContractRepository, DocumentRepository

### 4. Presentation Layer (`api/v1/`)

**Ответственность**: парсинг HTTP-запросов, валидация, вызов use-cases, форматирование ответов.

```python
@router.post("/documents/upload", response_model=ExtractionResultDTO)
async def upload_document(file: UploadFile) -> ExtractionResultDTO:
    # 1. Валидировать mime-type
    # 2. Читать bytes
    # 3. Вызвать use-case
    result = await extract_contract_use_case(file.file)
    # 4. Преобразовать в DTO и вернуть
    return ExtractionResultDTO.from_domain(result)
```

DTO (Data Transfer Object) совпадают по структуре с доменными моделями, но предназначены для HTTP.

## Пайплайн извлечения (детально)

```
┌─────────────────────┐
│  Загруженный файл   │
│  (PDF / DOC / DOCX) │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ 1. Конвертация      │
│ (если нужно)        │ ← soffice: DOC/DOCX → PDF
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ 2. Классификация    │
│ Текстовый? Скан?    │ ← pdfplumber/PyMuPDF: check chars per page
└──────────┬──────────┘
           │
      ┌────┴─────┐
      │           │
      ▼           ▼
 ┌────────┐   ┌────────┐
 │ Текст  │   │ Скан   │
 └────┬───┘   └───┬────┘
      │           │
      ▼           ▼
  ┌──────┐    ┌────────────┐
  │ Text │    │ PDF→IMG    │
  │Extract   │ (300 DPI)   │
  └──┬───┘   │ +pytesseract
     │       └──────┬─────┘
     │              │
     └──────┬───────┘
            │
            ▼
   ┌──────────────────┐
   │ Extracted Text   │
   │ (per page)       │
   └────────┬─────────┘
            │
            ▼
   ┌──────────────────┐
   │ Chunking         │  ← Разбить на N-страничные чанки
   │ (if long doc)    │     (default: 6 страниц на чанк)
   └────────┬─────────┘
            │
   ┌────────▼──────────┐
   │ LLM Extraction    │
   │ per chunk         │ ← POST to LM Studio /v1/chat/completions
   │ JSON response     │    with strict schema
   └────────┬──────────┘
            │
   ┌────────▼──────────┐
   │ Merge partial     │ ← Приоритет: непустое значение
   │ results           │
   └────────┬──────────┘
            │
   ┌────────▼──────────┐
   │ Pydantic validate │ ← Если ошибка: 1 retry + fallback
   │ ContractFields    │
   └────────┬──────────┘
            │
   ┌────────▼──────────────┐
   │ LLM Summarization     │
   │ (map-reduce if long)  │ ← Per-page → Final summary
   └────────┬───────────────┘
            │
   ┌────────▼──────────────┐
   │ ExtractionResult      │
   │ {fields, summary,     │
   │  partial, pages}      │
   └──────────────────────┘
```

## Данные, которые мы извлекаем

**Модель**: `ContractFields` (Pydantic)

```python
class ContractFields(BaseModel):
    document_type: str | None          # "Договор", "Счет-фактура" и т.д.
    document_number: str | None
    document_date: str | None          # ISO YYYY-MM-DD
    supplier_name: str | None
    customer_name: str | None
    service_date: str | None
    amount: str | None                 # Строкой для сохранения формата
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

**Правило**: все поля опциональны (могут быть `null`). Никаких выдуманных значений.

## Результат извлечения

**Модель**: `ExtractionResult`

```python
class ExtractionResult(BaseModel):
    fields: ContractFields
    summary: str                       # Аналитическое резюме
    partial: bool = False              # True если была ошибка валидации + fallback
    source_pages: int                  # Кол-во страниц в исходном документе
    document_id: str | None = None     # Временный ID для сессии
```

## Хранение

**БД**: SQLite (локальное хранилище)

**ORM-модели**:

```python
# Contract — сохранённый результат извлечения
class ContractORM:
    id: str (UUID)
    document_name: str
    fields: JSON (ContractFields)
    summary: str
    source_pages: int
    partial: bool
    created_at: datetime
    updated_at: datetime

# Document — метаданные исходного файла (опционально)
class DocumentORM:
    id: str
    original_name: str
    mime_type: str
    size: int
    kind: str (TEXT_PDF | SCANNED_PDF)
    created_at: datetime

# Page — постраничный текст (опционально, для истории)
class PageORM:
    id: str
    document_id: str
    page_number: int
    text: str
    created_at: datetime
```

## Зависимости между компонентами

```
┌─────────────────────────────────┐
│      Presentation (API/v1)      │  HTTP слой
├─────────────────────────────────┤
│       Application Layer         │  Use-cases
│  (extract_contract, summarize)  │
├─────────────────────────────────┤
│         Domain Layer            │  Бизнес-логика
│  (ContractFields, Document)     │
├─────────────────────────────────┤
│      Infrastructure Layer       │  Внешние сервисы
│ (LLM, PDF, OCR, DB, Conversion)│
└─────────────────────────────────┘

    ↓ Dependency Injection via Protocols
    
    Application зависит от Infrastructure (через Protocol)
    но Infrastructure не зависит от Application/Presentation
    Domain не зависит ни от чего
```

## Тестирование

Благодаря слоистой архитектуре, тестирование просто:

1. **Domain**: чистые unit-тесты (нет IO)
2. **Application**: интеграционные тесты с mock-инфраструктурой (LLMClient = Mock)
3. **Infrastructure**: интеграционные тесты с реальными сервисами (или контейнеры)
4. **API**: end-to-end тесты (HTTP)

## Расширение

Если понадобится:

- **Добавить новый LLM-провайдер**: создать новый класс в `infrastructure/llm/`, реализующий Protocol
- **Поддержать новый формат документа**: добавить экстрактор в `infrastructure/pdf/`
- **Изменить схему извлечения**: обновить `domain/contract/models.py` (все остальное подхватит Pydantic)
- **Перенести в большую систему**: скопировать `domain/` + `application/` в новый проект, переимплементировать Infrastructure

**Архитектура готова к масштабированию.**
