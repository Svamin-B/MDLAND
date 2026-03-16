"""
Build an X12 270 Eligibility Benefit Request from patient and insurance data.

Produces a minimal but valid 005010X279A1 270 for health benefit plan coverage (EQ*30).
Used by the clearinghouse provider to send a real eligibility request.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from models import InsuranceModel, PatientModel

# X12 segment/element separators
SEG_TERM = "~"
ELM = "*"
SUB = ":"

# Default IDs when not in config (clearinghouse may replace or use for routing)
DEFAULT_SENDER_ID = "MDLAND"
DEFAULT_RECEIVER_ID = "CLEARING"
DEFAULT_PROVIDER_ID = "1234567890"
DEFAULT_PAYER_ID = "87726"  # example; real payers have specific IDs


def _safe(s: str, max_len: Optional[int] = None) -> str:
    """Remove invalid characters for X12 and truncate."""
    if not s:
        return ""
    out = re.sub(r"[^\w\s\-\.]", "", str(s).strip())
    return out[:max_len] if max_len else out


def _format_dob(dob: str) -> str:
    """Convert DOB to YYYYMMDD."""
    if not dob:
        return "19000101"
    s = re.sub(r"[\s\-/]", "", dob)
    if len(s) == 8 and s.isdigit():
        return s
    if len(s) == 6 and s.isdigit():
        return "19" + s if s.startswith(("9", "0")) else "20" + s
    return "19000101"


def _name_parts(full_name: str) -> tuple[str, str]:
    """Split 'Last First' or 'First Last' into (last, first). Simple heuristic."""
    parts = full_name.strip().split(None, 1)
    if len(parts) == 0:
        return ("", "")
    if len(parts) == 1:
        return (parts[0], "")
    return (parts[1], parts[0])  # assume "First Last"


def build_270(
    patient: PatientModel,
    insurance: InsuranceModel,
    *,
    sender_id: str = DEFAULT_SENDER_ID,
    receiver_id: str = DEFAULT_RECEIVER_ID,
    payer_id: Optional[str] = None,
    provider_id: Optional[str] = None,
    trace_id: Optional[str] = None,
    date_of_service: Optional[datetime] = None,
) -> str:
    """
    Build a 270 transaction set (005010X279A1) for health benefit plan coverage.

    Returns the full interchange (ISA through IEA) as a single string.
    """
    now = datetime.now(timezone.utc)
    dos = date_of_service or now
    dos_str = dos.strftime("%Y%m%d")
    time_str = now.strftime("%H%m")
    control = now.strftime("%H%M%S")[-6:].zfill(6)

    pid = (provider_id or DEFAULT_PROVIDER_ID).ljust(9)[:9]
    pay_id = (payer_id or DEFAULT_PAYER_ID).strip()
    trn = trace_id or (now.strftime("%Y%m%d%H%M%S") + control)

    # Subscriber: use patient as subscriber for self coverage; name from insurance.subscriberName or patient
    sub_name = (insurance.subscriberName or "").strip() or f"{patient.firstName} {patient.lastName}"
    last_name, first_name = _name_parts(sub_name)
    if not last_name:
        last_name = _safe(patient.lastName, 60)
    if not first_name:
        first_name = _safe(patient.firstName, 35)
    member_id = _safe(insurance.memberId, 80)
    dob = _format_dob(patient.dob)
    sex = "M" if (patient.sex or "").strip().upper().startswith("M") else "F"

    payer_name = _safe(insurance.payerName, 35)
    addr = _safe(patient.addressLine1 or "", 55)
    city = _safe(patient.city or "CITY", 30)
    state = (patient.state or "NY").strip().upper()[:2]
    zip_code = re.sub(r"\D", "", patient.postalCode or "00000")[:15]

    # ISA must use ':' in position 16 (component element separator)
    isa = f"ISA{ELM}00{ELM}          {ELM}00{ELM}          {ELM}ZZ{ELM}{(sender_id or DEFAULT_SENDER_ID).ljust(15)[:15]}{ELM}ZZ{ELM}{(receiver_id or DEFAULT_RECEIVER_ID).ljust(15)[:15]}{ELM}{now.strftime('%y%m%d')}{ELM}{time_str}{ELM}^{ELM}00501{ELM}{control}{ELM}0{ELM}P{ELM}{SUB}"
    gs = f"GS{ELM}HS{ELM}{(sender_id or DEFAULT_SENDER_ID)[:9]}{ELM}{(receiver_id or DEFAULT_RECEIVER_ID)[:9]}{ELM}{now.strftime('%Y%m%d')}{ELM}{time_str}{ELM}1{ELM}X{ELM}005010X279A1"
    st = "ST*270*0001*005010X279A1"
    bht = f"BHT*0022*13*{trn[:50]}*{dos_str}*{time_str}"
    hl1 = "HL*1**20*1"
    nm1_pr = f"NM1*PR*2*{payer_name}*****PI*{pay_id}"
    hl2 = "HL*2*1*21*1"
    nm1_1p = f"NM1*1P*2*MDLAND*****XX*{pid}"
    hl3 = "HL*3*2*22*0"
    trn_seg = f"TRN*1*{trn[:50]}*{member_id[:50]}"
    nm1_il = f"NM1*IL*1*{last_name}*{first_name}***MI*{member_id}"
    n3 = f"N3*{addr}" if addr else None
    n4 = f"N4*{city}*{state}*{zip_code}"
    dmg = f"DMG*D8*{dob}*{sex}"
    dtp = f"DTP*291*D8*{dos_str}"
    eq = "EQ*30"

    body = [st, bht, hl1, nm1_pr, hl2, nm1_1p, hl3, trn_seg, nm1_il]
    if n3:
        body.append(n3)
    body.extend([n4, dmg, dtp, eq])
    seg_count = len(body) + 1
    se = f"SE*{seg_count}*0001"
    body.append(se)

    ge = "GE*1*1"
    iea = "IEA*1*000000001"
    full = [isa, gs] + body + [ge, iea]
    return SEG_TERM.join(full)
