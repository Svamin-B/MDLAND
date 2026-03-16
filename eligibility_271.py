"""
X12 271 response parser. Parses any 271 eligibility response into a structured summary.

Supports:
- Coverage status (EB*1* segments, service type 30 = health benefit)
- Copays (EB*B*IND*98**amount)
- Pharmacy BIN/PCN/Group (REF*6P, REF*HJ, REF*CE)
- Optional: deductible (EB service type 31), coinsurance (EB service type 32)
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from models import (
    CopaysModel,
    CoinsuranceModel,
    DeductibleModel,
    EligibilitySummaryModel,
    PharmacyModel,
)

logger = logging.getLogger(__name__)

# Service type codes commonly used in 271 EB segments (X12 1332)
SVC_TYPE_COPAY = "98"
SVC_TYPE_HEALTH_BENEFIT = "30"
SVC_TYPE_DEDUCTIBLE = "31"
SVC_TYPE_COINSURANCE = "32"
# REF qualifiers for pharmacy (X12 127)
REF_PHARMACY_BIN = "6P"
REF_PHARMACY_PCN = "HJ"
REF_PHARMACY_GROUP = "CE"


def _segment_lines(raw_271: str) -> List[str]:
    """Split 271 into segment lines (by ~), strip whitespace, drop empty."""
    return [s.strip() for s in raw_271.replace("\r", "\n").split("~") if s.strip()]


def _parse_status(segments: List[str]) -> str:
    """Determine coverage status from EB*1* segments. *30* indicates active health benefit."""
    for seg in segments:
        if not seg.startswith("EB*1*"):
            continue
        if "*30*" in seg or "*23*" in seg:
            return "active"
        if "*6*" in seg or "*I*" in seg:
            return "inactive"
    return "unknown"


def _parse_copays(segments: List[str]) -> CopaysModel:
    """Extract copay amounts from EB*B*IND*98**<amount> segments (order: office, specialist, urgent, ER)."""
    amounts: List[float] = []
    for seg in segments:
        if not seg.startswith("EB*"):
            continue
        parts = seg.split("*")
        if len(parts) < 6:
            continue
        qualifier = parts[1]
        service_type = (parts[3] if len(parts) > 3 else "") or ""
        amount_str = (parts[5] if len(parts) > 5 else "").replace("~", "").strip()
        if qualifier == "B" and service_type == SVC_TYPE_COPAY and amount_str:
            try:
                amounts.append(float(amount_str))
            except ValueError:
                continue
    return CopaysModel(
        office=amounts[0] if len(amounts) > 0 else None,
        specialist=amounts[1] if len(amounts) > 1 else None,
        urgentCare=amounts[2] if len(amounts) > 2 else None,
        er=amounts[3] if len(amounts) > 3 else None,
    )


def _parse_pharmacy(segments: List[str]) -> PharmacyModel:
    """Extract pharmacy BIN, PCN, Group from REF segments."""
    result: Dict[str, Optional[str]] = {"bin": None, "pcn": None, "group": None}
    for seg in segments:
        if not seg.startswith("REF*"):
            continue
        parts = seg.split("*")
        if len(parts) < 3:
            continue
        qualifier = parts[1]
        value = parts[2].replace("~", "").strip()
        if qualifier == REF_PHARMACY_BIN:
            result["bin"] = value
        elif qualifier == REF_PHARMACY_PCN:
            result["pcn"] = value
        elif qualifier == REF_PHARMACY_GROUP:
            result["group"] = value
    return PharmacyModel(**result)


def _parse_deductible(segments: List[str]) -> Optional[DeductibleModel]:
    """Extract deductible from EB segments with service type 31."""
    for seg in segments:
        if not seg.startswith("EB*"):
            continue
        parts = seg.split("*")
        if len(parts) < 4:
            continue
        svc_type = parts[3] if len(parts) > 3 else ""
        if svc_type != SVC_TYPE_DEDUCTIBLE:
            continue
        amount_str = parts[5] if len(parts) > 5 else ""
        try:
            amount = float(amount_str) if amount_str else None
        except ValueError:
            amount = None
        if amount is not None:
            return DeductibleModel(amount=amount, remaining=None, period=None)
    return None


def _parse_coinsurance(segments: List[str]) -> Optional[CoinsuranceModel]:
    """Extract coinsurance from EB segments with service type 32."""
    for seg in segments:
        if not seg.startswith("EB*"):
            continue
        parts = seg.split("*")
        if len(parts) < 4:
            continue
        svc_type = parts[3] if len(parts) > 3 else ""
        if svc_type != SVC_TYPE_COINSURANCE:
            continue
        amount_str = parts[5] if len(parts) > 5 else ""
        try:
            pct = float(amount_str) if amount_str else None
        except ValueError:
            pct = None
        if pct is not None:
            return CoinsuranceModel(percentage=pct, serviceType=svc_type)
    return None


def parse_271(raw_271: str) -> EligibilitySummaryModel:
    """
    Parse a raw X12 271 response into an EligibilitySummaryModel.
    Handles malformed input by returning unknown status and empty copays/pharmacy.
    """
    if not raw_271 or not raw_271.strip():
        logger.warning("parse_271: empty 271 content")
        return EligibilitySummaryModel(
            status="unknown",
            copays=CopaysModel(),
            pharmacy=PharmacyModel(),
            raw271=raw_271 or "",
        )
    try:
        segments = _segment_lines(raw_271)
        return EligibilitySummaryModel(
            status=_parse_status(segments),
            copays=_parse_copays(segments),
            pharmacy=_parse_pharmacy(segments),
            raw271=raw_271.strip(),
            deductible=_parse_deductible(segments),
            coinsurance=_parse_coinsurance(segments),
        )
    except Exception as e:
        logger.exception("parse_271 failed: %s", e)
        return EligibilitySummaryModel(
            status="unknown",
            copays=CopaysModel(),
            pharmacy=PharmacyModel(),
            raw271=raw_271.strip(),
        )
