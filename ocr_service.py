"""
OCR service: image bytes → plain text only.

Single responsibility: turn image bytes into a string. No parsing, no document-specific logic.
Callers (license_parser, insurance_parser) consume this text.
"""

from __future__ import annotations

from typing import Optional

import pytesseract
from PIL import Image
import io


def image_bytes_to_text(image_bytes: bytes, lang: Optional[str] = None) -> str:
    """
    Run OCR on image bytes and return raw text.

    Args:
        image_bytes: Raw image bytes (JPEG, PNG, etc.).
        lang: Tesseract language code (e.g. 'eng'). Default uses Tesseract default.

    Returns:
        Extracted text, or empty string if image cannot be read.
    """
    if not image_bytes:
        return ""

    try:
        image = Image.open(io.BytesIO(image_bytes))
        image = _ensure_rgb(image)
        kwargs = {} if lang is None else {"lang": lang}
        return pytesseract.image_to_string(image, **kwargs) or ""
    except Exception:
        # Tesseract missing, bad image, or other OCR failure: return empty so parsers still run.
        return ""



def _ensure_rgb(image: Image.Image) -> Image.Image:
    """Convert to RGB if necessary so Tesseract gets a consistent format."""
    if image.mode in ("RGB", "L"):
        return image
    return image.convert("RGB")
