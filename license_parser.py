"""
Driver's license parser: OCR text → structured license fields.

Consumes plain text only (from ocr_service). No image handling.
Extracts: first name, middle name, last name, DOB, address, city, state, ZIP.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class LicenseFields:
    first_name: str = ""
    middle_name: str = ""
    last_name: str = ""
    dob: str = ""
    address: str = ""
    city: str = ""
    state: str = ""
    postal_code: str = ""


# Common label patterns (case-insensitive, allow colon/dash)
LABEL_DOB = re.compile(
    r"(?:date\s+of\s+birth|dob|birth\s+date|b\.?\s*date)[\s:\-]*(\S.*?)(?=\n|$)",
    re.IGNORECASE | re.DOTALL,
)
LABEL_ADDRESS = re.compile(
    r"(?:address|addr\.?|street)[\s:\-]*(\S.*?)(?=\n|$)",
    re.IGNORECASE | re.DOTALL,
)
LABEL_CITY_STATE_ZIP = re.compile(
    r"([A-Za-z\s\.]+)\s*,?\s*([A-Z]{2})\s+(\d{5}(?:-\d{4})?)",
    re.IGNORECASE,
)
# Name line: often "LAST FIRST M" or "LAST, FIRST M" or "First Middle Last"
NAME_LINE = re.compile(
    r"(?:name|nm)[\s:\-]*([^\n]+)",
    re.IGNORECASE,
)
# Standalone date formats
DATE_MMDDYYYY = re.compile(r"\b(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})\b")
DATE_YYYYMMDD = re.compile(r"\b(\d{4})[/\-](\d{1,2})[/\-](\d{1,2})\b")
DATE_MMDDYY = re.compile(r"\b(\d{1,2})[/\-](\d{1,2})[/\-](\d{2})\b")
# 5 or 9 digit ZIP
ZIP_RE = re.compile(r"\b(\d{5})(?:-\d{4})?\b")
# Two-letter state
STATE_RE = re.compile(r"\b([A-Z]{2})\b")


def _normalize_dob(m: re.Match) -> str:
    """Return YYYY-MM-DD from match groups (month, day, year or year, month, day)."""
    g = m.groups()
    if len(g) != 3:
        return ""
    a, b, c = g
    if len(a) == 4:  # YYYY-MM-DD
        return f"{a}-{b.zfill(2)}-{c.zfill(2)}"
    if len(c) == 4:  # MM-DD-YYYY
        return f"{c}-{a.zfill(2)}-{b.zfill(2)}"
    # MM-DD-YY
    year = f"20{c}" if int(c) < 50 else f"19{c}"
    return f"{year}-{a.zfill(2)}-{b.zfill(2)}"


def _parse_name_line(line: str) -> tuple[str, str, str]:
    """Try to split a single name line into first, middle, last."""
    line = line.strip()
    if not line:
        return "", "", ""
    # "LAST, FIRST M" or "LAST FIRST M"
    if "," in line:
        parts = [p.strip() for p in line.split(",", 1)]
        if len(parts) == 2:
            last = parts[0].strip()
            first_mid = parts[1].strip().split()
            first = first_mid[0] if first_mid else ""
            mid = first_mid[1] if len(first_mid) > 1 else ""
            return first, mid, last
    # "First Middle Last" or "LAST FIRST M"
    tokens = line.split()
    if len(tokens) == 1:
        return tokens[0], "", ""
    if len(tokens) == 2:
        return tokens[0], "", tokens[1]
    # 3+: assume First Middle Last (or Last First Middle depending on casing)
    if tokens[-1].isupper() and tokens[0].isupper():
        return tokens[0], " ".join(tokens[1:-1]), tokens[-1]
    return tokens[0], " ".join(tokens[1:-1]) if len(tokens) > 2 else "", tokens[-1]


def parse_license_text(ocr_text: str) -> LicenseFields:
    """
    Extract structured fields from driver's license OCR text.

    Args:
        ocr_text: Raw text from ocr_service.image_bytes_to_text (license image).

    Returns:
        LicenseFields with first_name, middle_name, last_name, dob, address, city, state, postal_code.
    """
    out = LicenseFields()
    if not (ocr_text or ocr_text.strip()):
        return out

    text = ocr_text.replace("\r\n", "\n")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    # DOB from label
    m = LABEL_DOB.search(text)
    if m:
        chunk = m.group(1).strip()
        dm = DATE_MMDDYYYY.search(chunk) or DATE_YYYYMMDD.search(chunk) or DATE_MMDDYY.search(chunk)
        if dm:
            out.dob = _normalize_dob(dm)

    # If no labeled DOB, try any clear date on the card
    if not out.dob:
        for line in lines:
            dm = DATE_MMDDYYYY.search(line) or DATE_YYYYMMDD.search(line)
            if dm:
                out.dob = _normalize_dob(dm)
                break

    # Address from label
    m = LABEL_ADDRESS.search(text)
    if m:
        out.address = m.group(1).strip().split("\n")[0].strip()

    # City, state, ZIP from "City, ST 12345" pattern
    m = LABEL_CITY_STATE_ZIP.search(text)
    if m:
        out.city = m.group(1).strip().rstrip(",")
        out.state = m.group(2).upper()
        out.postal_code = m.group(3)
    else:
        for line in lines:
            zm = ZIP_RE.search(line)
            sm = STATE_RE.search(line)
            if zm and sm:
                out.state = sm.group(1).upper()
                out.postal_code = zm.group(1)
                rest = line[: sm.start()].strip().rstrip(",")
                if rest:
                    out.city = rest
                break

    # Name from "Name" label or first substantial line
    m = NAME_LINE.search(text)
    if m:
        name_line = m.group(1).strip().split("\n")[0]
        first, mid, last = _parse_name_line(name_line)
        out.first_name = first
        out.middle_name = mid
        out.last_name = last
    else:
        for line in lines:
            if any(x in line.lower() for x in ("driver", "license", "id", "sample", "usa")):
                continue
            if re.match(r"^[\d\s/\-]+$", line):
                continue
            if len(line) > 4 and (STATE_RE.search(line) or ZIP_RE.search(line)):
                continue
            first, mid, last = _parse_name_line(line)
            if first or last:
                out.first_name = first
                out.middle_name = mid
                out.last_name = last
                break

    return out
