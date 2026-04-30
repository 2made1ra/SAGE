import asyncio
from pathlib import Path

from app.config import settings
from app.logging import get_logger

log = get_logger(__name__)


class ConversionError(RuntimeError):
    pass


async def convert_to_pdf(src: Path, out_dir: Path) -> Path:
    """Convert DOC/DOCX/RTF/ODT to PDF via headless LibreOffice.

    Returns path to the produced PDF inside `out_dir`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        settings.soffice_bin,
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(out_dir),
        str(src),
    ]
    log.info("soffice convert: %s", src.name)
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise ConversionError(
            f"soffice failed (rc={proc.returncode}): {stderr.decode(errors='ignore')}"
        )
    produced = out_dir / (src.stem + ".pdf")
    if not produced.exists():
        raise ConversionError(f"converted PDF not found at {produced}")
    return produced
