from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    lm_studio_url: str = "http://localhost:1234"
    lm_studio_model: str = "google/gemma-4-e4b"
    lm_studio_timeout: float = 300.0

    tesseract_lang: str = "rus+eng"
    soffice_bin: str = "/Applications/LibreOffice.app/Contents/MacOS/soffice"

    db_path: Path = Path("./data/bob.sqlite")
    data_dir: Path = Path("./data")

    ocr_dpi: int = 300
    text_pdf_min_chars_per_page: int = 50
    llm_page_chunk_size: int = 6


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
