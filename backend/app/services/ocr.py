"""OCR runtime helpers."""

from __future__ import annotations

from io import BytesIO
import logging
import shutil

from PIL import Image, ImageOps
import pytesseract

from app.core.config import get_settings
from app.core.exceptions import BadRequestException

logger = logging.getLogger(__name__)


def _configure_tesseract() -> None:
    settings = get_settings()
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd


def get_ocr_runtime_status() -> tuple[bool, str]:
    """Check whether OCR runtime is available for image imports."""
    settings = get_settings()
    if settings.ocr_provider == "none":
        return False, "OCR provider is disabled (OCR_PROVIDER=none)."

    _configure_tesseract()
    executable = settings.tesseract_cmd or shutil.which("tesseract")
    if not executable:
        return False, "Tesseract executable was not found in PATH."

    try:
        version = str(pytesseract.get_tesseract_version())
    except pytesseract.TesseractNotFoundError:
        return False, "Tesseract executable is configured but not callable."
    except Exception as exc:  # pragma: no cover - defensive branch
        return False, f"Tesseract runtime check failed: {exc}"

    return True, f"Tesseract available ({version}) at {executable}."


def log_ocr_runtime_status() -> None:
    """Log OCR status on startup for easier production diagnostics."""
    is_available, message = get_ocr_runtime_status()
    if is_available:
        logger.info("OCR runtime ready", extra={"details": message})
    else:
        logger.warning("OCR runtime not ready", extra={"details": message})


def extract_text_from_image(content: bytes) -> str:
    """Extract OCR text from image bytes."""
    settings = get_settings()
    if settings.ocr_provider == "none":
        raise BadRequestException("Image OCR is disabled by server configuration.")

    _configure_tesseract()
    try:
        image = Image.open(BytesIO(content)).convert("L")
        # Improve OCR accuracy for low-contrast screenshots/scans.
        enhanced = ImageOps.autocontrast(image)
        extracted = pytesseract.image_to_string(enhanced, lang=settings.ocr_language).strip()
    except pytesseract.TesseractNotFoundError as exc:
        raise BadRequestException(
            "Image OCR needs Tesseract runtime. Install Tesseract and set TESSERACT_CMD if needed."
        ) from exc

    if not extracted:
        raise BadRequestException("OCR completed but no text was detected in the uploaded image.")
    return extracted

