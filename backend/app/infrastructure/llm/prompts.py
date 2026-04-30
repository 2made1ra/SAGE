FIELDS_SCHEMA_HINT = """{
  "document_type": "",
  "document_number": "",
  "document_date": "",
  "supplier_name": "",
  "customer_name": "",
  "service_date": "",
  "amount": "",
  "vat": "",
  "valid_until": "",
  "supplier_inn": "",
  "supplier_kpp": "",
  "supplier_bik": "",
  "supplier_account": "",
  "customer_inn": "",
  "customer_kpp": "",
  "customer_bik": "",
  "customer_account": ""
}"""

EXTRACT_SYSTEM = (
    "Ты извлекаешь поля из российских договоров и сопутствующих документов. "
    "Отвечай ТОЛЬКО валидным JSON-объектом по заданной схеме, без комментариев и markdown. "
    "Если значение поля не найдено в тексте — поставь null. Никогда не выдумывай значения. "
    "Даты по возможности приводи к формату YYYY-MM-DD. "
    "Денежные суммы оставляй строкой как в документе."
)


def extract_user_prompt(text: str) -> str:
    return (
        "Извлеки из документа поля по схеме ниже и верни JSON. "
        "Все ключи обязательны, значения — строка или null.\n\n"
        f"Схема:\n{FIELDS_SCHEMA_HINT}\n\n"
        f"Текст документа:\n{text}"
    )


def extract_retry_prompt(text: str, prev_error: str) -> str:
    return (
        "Предыдущий ответ не прошёл валидацию JSON: "
        f"{prev_error}\n"
        "Верни строго один JSON-объект по схеме, без пояснений и markdown.\n\n"
        f"Схема:\n{FIELDS_SCHEMA_HINT}\n\n"
        f"Текст документа:\n{text}"
    )


SUMMARIZE_PAGE_SYSTEM = (
    "Ты делаешь краткие саммари страниц российских договоров. "
    "Отвечай 2-4 предложениями на русском, без воды, без markdown."
)


def summarize_page_prompt(page_number: int, text: str) -> str:
    return f"Страница {page_number}. Сделай краткое саммари ключевых пунктов:\n\n{text}"


SUMMARIZE_REDUCE_SYSTEM = (
    "Ты собираешь финальное саммари договора из саммари по страницам. "
    "Ответ — связный абзац на русском, 4-8 предложений, без markdown."
)


def summarize_reduce_prompt(page_summaries: list[str]) -> str:
    joined = "\n".join(f"- {s}" for s in page_summaries if s.strip())
    return (
        "Ниже саммари по страницам договора. Собери единое связное саммари документа:\n\n"
        f"{joined}"
    )
