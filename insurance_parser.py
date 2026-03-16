"""
Insurance card parser: OCR text → structured insurance fields.

Consumes plain text only (from ocr_service). No image handling.
Extracts: payer name, member ID, group number, pharmacy BIN.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class InsuranceFields:
    payer_name: str = ""
    member_id: str = ""
    group_number: str = ""
    pharmacy_bin: str = ""


# Label-style extraction (label followed by value on same or next line)
MEMBER_ID = re.compile(
    r"(?:member\s+id|id\s*#?|member\s*#?)[\s:\-]*([A-Za-z0-9\s\-]+?)(?=\n|$|group|dependent)",
    re.IGNORECASE | re.DOTALL,
)
GROUP = re.compile(
    r"(?:group\s*(?:number|#)?|group\s*#?)[\s:\-]*(\d[\d\s\-]*)",
    re.IGNORECASE,
)
RX_BIN = re.compile(
    r"(?:rx\s*bin|bin\s*#?|bin)[\s:\-]*(\d{6,})",
    re.IGNORECASE,
)
# Payer often appears at top as company name (e.g. "UnitedHealthcare", "Aetna")
# Match line that looks like a plan/payer name (no digits, reasonable length)
PAYER_TOP = re.compile(
    r"^([A-Za-z\s&\-]+(?:Health|Care|Insurance|Group|Blue|Cigna|Aetna|United|Anthem|Humana))",
    re.IGNORECASE | re.MULTILINE,
)


def _clean_value(s: str) -> str:
    """Strip and collapse internal spaces; remove newlines."""
    return " ".join(s.split()).strip()


def _digits_only(s: str) -> str:
    return "".join(c for c in s if c.isdigit())


def parse_insurance_text(ocr_text: str) -> InsuranceFields:
    """
    Extract structured fields from insurance card OCR text.

    Args:
        ocr_text: Raw text from ocr_service.image_bytes_to_text (insurance front/back).

    Returns:
        InsuranceFields with payer_name, member_id, group_number, pharmacy_bin.
    """
    out = InsuranceFields()
    if not (ocr_text or ocr_text.strip()):
        return out

    text = ocr_text.replace("\r\n", "\n")

    # Member ID
    m = MEMBER_ID.search(text)
    if m:
        raw = _clean_value(m.group(1))
        out.member_id = _digits_only(raw) or raw

    # Group number
    m = GROUP.search(text)
    if m:
        out.group_number = _digits_only(m.group(1))

    # Pharmacy BIN (typically 6 digits)
    m = RX_BIN.search(text)
    if m:
        out.pharmacy_bin = _digits_only(m.group(1))[:9]

    # Payer name: first line that looks like a carrier name
    m = PAYER_TOP.search(text)
    if m:
        out.payer_name = _clean_value(m.group(1))
    else:
        for line in text.splitlines():
            line = line.strip()
            if not line or len(line) < 4:
                continue
            if line.isdigit() or re.match(r"^\d+\s+\d+", line):
                continue
            if "member" in line.lower() or "group" in line.lower() or "copay" in line.lower():
                continue
            if any(x in line.lower() for x in ("health", "care", "insurance", "united", "blue", "aetna", "cigna")):
                out.payer_name = _clean_value(line)
                break

    return out
