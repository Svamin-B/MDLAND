"""
Document ingestion: orchestrates image validation, OCR, parsing, normalization, and confidence.

Uses:
- ocr_service: image bytes → text only.
- license_parser: OCR text → license fields (first/middle/last, DOB, address, city/state/ZIP).
- insurance_parser: OCR text → insurance fields (payer, member ID, group, pharmacy BIN).

Those modules stay separate; this layer wires them and produces canonical Patient + Insurance
plus per-field confidence for the API.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

from fastapi import UploadFile

from models import InsuranceModel, PatientModel
from insurance_parser import InsuranceFields, parse_insurance_text
from license_parser import LicenseFields, parse_license_text
from ocr_service import image_bytes_to_text


class DocumentType(str, Enum):
    LICENSE = "license"
    INSURANCE_FRONT = "insurance_front"
    INSURANCE_BACK = "insurance_back"


@dataclass
class ImageQualityReport:
    ok: bool
    issues: List[str]
    width: Optional[int] = None
    height: Optional[int] = None


@dataclass
class FieldConfidence:
    value: str
    confidence: float
    source_document: DocumentType
    is_valid: bool
    validation_issues: List[str]


def validate_image_basic(filename: str, size_bytes: int) -> ImageQualityReport:
    issues: List[str] = []
    allowed_ext = {".jpg", ".jpeg", ".png", ".webp"}
    parts = filename.lower().rsplit(".", 1)
    if len(parts) == 2:
        ext = "." + parts[1]
        if ext not in allowed_ext:
            issues.append(f"Unsupported file type: {ext}")
    else:
        issues.append("Missing file extension")

    max_mb = 15
    if size_bytes > max_mb * 1024 * 1024:
        issues.append(f"File larger than {max_mb}MB")

    min_bytes = 10 * 1024
    if size_bytes < min_bytes:
        issues.append("File is suspiciously small; may be corrupt or too low resolution")

    return ImageQualityReport(ok=len(issues) == 0, issues=issues)


def _normalize_name(value: str) -> str:
    return value.strip().upper()


def _normalize_dob(value: str) -> str:
    value = value.strip().replace("/", "-")
    if len(value) == 8 and value.isdigit():
        return f"{value[0:4]}-{value[4:6]}-{value[6:8]}"
    return value


def _normalize_state(value: str) -> str:
    return value.strip().upper()[0:2] if value.strip() else ""


def _normalize_member_id(value: str) -> str:
    return "".join(c for c in value if c.isalnum() or c in "-").strip()


def _confidence_for_extracted(raw: str) -> float:
    if not raw or not raw.strip():
        return 0.0
    base = 0.85
    if any(ch in raw for ch in {"?", "#", "!"}):
        base -= 0.2
    if len(raw.strip()) < 2:
        base -= 0.2
    return max(0.1, min(base, 0.99))


def _validate_non_empty(label: str, value: str) -> Tuple[bool, List[str]]:
    if value.strip() and value.strip() not in ("—", "?"):
        return True, []
    return False, [f"{label} is empty or placeholder after normalization"]


def _license_to_patient_and_fields(lic: LicenseFields) -> Tuple[PatientModel, Dict[str, FieldConfidence]]:
    fields: Dict[str, FieldConfidence] = {}
    placeholder = "—"

    first = _normalize_name(lic.first_name) or placeholder
    middle = _normalize_name(lic.middle_name)
    last = _normalize_name(lic.last_name) or placeholder
    ok, issues = _validate_non_empty("First name", first)
    fields["firstName"] = FieldConfidence(
        value=first,
        confidence=_confidence_for_extracted(lic.first_name),
        source_document=DocumentType.LICENSE,
        is_valid=ok,
        validation_issues=issues,
    )
    ok, issues = _validate_non_empty("Last name", last)
    fields["lastName"] = FieldConfidence(
        value=last,
        confidence=_confidence_for_extracted(lic.last_name),
        source_document=DocumentType.LICENSE,
        is_valid=ok,
        validation_issues=issues,
    )

    dob = _normalize_dob(lic.dob) if lic.dob else ""
    if not dob and lic.dob:
        dob = lic.dob.strip()
    if not dob:
        dob = "1900-01-01"
    ok, issues = _validate_non_empty("Date of birth", dob)
    fields["dob"] = FieldConfidence(
        value=dob,
        confidence=_confidence_for_extracted(lic.dob),
        source_document=DocumentType.LICENSE,
        is_valid=ok,
        validation_issues=issues,
    )

    addr = lic.address.strip() or placeholder
    ok, issues = _validate_non_empty("Address", addr)
    fields["addressLine1"] = FieldConfidence(
        value=addr,
        confidence=_confidence_for_extracted(lic.address),
        source_document=DocumentType.LICENSE,
        is_valid=ok,
        validation_issues=issues,
    )

    city = _normalize_name(lic.city) or placeholder
    fields["city"] = FieldConfidence(
        value=city,
        confidence=_confidence_for_extracted(lic.city),
        source_document=DocumentType.LICENSE,
        is_valid=bool(city and city != placeholder),
        validation_issues=[] if city and city != placeholder else ["City missing"],
    )

    state = _normalize_state(lic.state)
    fields["state"] = FieldConfidence(
        value=state,
        confidence=_confidence_for_extracted(lic.state),
        source_document=DocumentType.LICENSE,
        is_valid=len(state) == 2,
        validation_issues=[] if len(state) == 2 else ["State should be 2-letter code"],
    )

    zipcode = "".join(c for c in lic.postal_code if c.isdigit())[:10] or placeholder
    fields["postalCode"] = FieldConfidence(
        value=zipcode,
        confidence=_confidence_for_extracted(lic.postal_code),
        source_document=DocumentType.LICENSE,
        is_valid=len(zipcode) >= 5 and zipcode != placeholder,
        validation_issues=[] if len(zipcode) >= 5 else ["ZIP required"],
    )

    patient = PatientModel(
        firstName=first,
        lastName=last,
        dob=dob,
        sex=None,
        addressLine1=addr if addr != placeholder else None,
        city=city if city != placeholder else None,
        state=state if len(state) == 2 else None,
        postalCode=zipcode if zipcode != placeholder else None,
    )
    return patient, fields


def _insurance_to_model_and_fields(ins: InsuranceFields) -> Tuple[InsuranceModel, Dict[str, FieldConfidence]]:
    fields: Dict[str, FieldConfidence] = {}
    placeholder = "—"

    payer = _normalize_name(ins.payer_name) if ins.payer_name else placeholder
    ok, issues = _validate_non_empty("Payer name", payer)
    fields["payerName"] = FieldConfidence(
        value=payer,
        confidence=_confidence_for_extracted(ins.payer_name),
        source_document=DocumentType.INSURANCE_FRONT,
        is_valid=ok,
        validation_issues=issues,
    )

    member_id = _normalize_member_id(ins.member_id) or placeholder
    ok, issues = _validate_non_empty("Member ID", member_id)
    fields["memberId"] = FieldConfidence(
        value=member_id,
        confidence=_confidence_for_extracted(ins.member_id),
        source_document=DocumentType.INSURANCE_FRONT,
        is_valid=ok,
        validation_issues=issues,
    )

    group = _normalize_member_id(ins.group_number) or ""
    fields["groupNumber"] = FieldConfidence(
        value=group,
        confidence=_confidence_for_extracted(ins.group_number),
        source_document=DocumentType.INSURANCE_FRONT,
        is_valid=True,
        validation_issues=[],
    )

    rx_bin = _normalize_member_id(ins.pharmacy_bin) or ""
    fields["rxBin"] = FieldConfidence(
        value=rx_bin,
        confidence=_confidence_for_extracted(ins.pharmacy_bin),
        source_document=DocumentType.INSURANCE_FRONT,
        is_valid=len(rx_bin) >= 6 if rx_bin else True,
        validation_issues=[],
    )

    insurance = InsuranceModel(
        payerName=payer,
        memberId=member_id,
        groupNumber=group or None,
        planName=None,
        subscriberName=None,
        rxBin=rx_bin or None,
        rxPcn=None,
        rxGroup=None,
    )
    return insurance, fields


async def extract_from_documents(
    license_image: UploadFile,
    insurance_front: UploadFile,
    insurance_back: Optional[UploadFile] = None,
) -> Dict[str, object]:
    license_bytes = await license_image.read()
    front_bytes = await insurance_front.read()
    back_bytes = b""
    if insurance_back is not None:
        back_bytes = await insurance_back.read()

    license_quality = validate_image_basic(license_image.filename or "license", len(license_bytes))
    front_quality = validate_image_basic(
        insurance_front.filename or "insurance_front",
        len(front_bytes),
    )

    license_text = image_bytes_to_text(license_bytes)
    insurance_text = image_bytes_to_text(front_bytes)
    if back_bytes:
        insurance_text = insurance_text + "\n" + image_bytes_to_text(back_bytes)

    license_fields = parse_license_text(license_text)
    insurance_fields = parse_insurance_text(insurance_text)

    patient, patient_fields = _license_to_patient_and_fields(license_fields)
    insurance, insurance_fields_out = _insurance_to_model_and_fields(insurance_fields)

    quality_reports = {
        "license": {"ok": license_quality.ok, "issues": license_quality.issues},
        "insurance_front": {"ok": front_quality.ok, "issues": front_quality.issues},
    }
    if insurance_back is not None:
        back_quality = validate_image_basic(
            insurance_back.filename or "insurance_back",
            len(back_bytes),
        )
        quality_reports["insurance_back"] = {"ok": back_quality.ok, "issues": back_quality.issues}

    field_confidences: Dict[str, Dict[str, object]] = {}
    for name, fc in {**patient_fields, **insurance_fields_out}.items():
        field_confidences[name] = {
            "value": fc.value,
            "confidence": fc.confidence,
            "source_document": fc.source_document.value,
            "is_valid": fc.is_valid,
            "validation_issues": fc.validation_issues,
        }

    return {
        "patient": patient,
        "insurance": insurance,
        "quality": quality_reports,
        "fields": field_confidences,
    }
