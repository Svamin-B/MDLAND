"""
271 content provider abstraction. Supplies raw 271 response for a given patient/insurance.

- Mock271Provider: returns configured sample 271 (file or built-in). For dev/test.
- Clearinghouse271Provider: builds 270 from patient/insurance, POSTs to clearinghouse URL, returns 271.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Optional

import httpx
from models import InsuranceModel, PatientModel

from build_270 import build_270

logger = logging.getLogger(__name__)

DEFAULT_SAMPLE_271 = "\n".join([
    "ISA*00*          *00*          *ZZ*UHC          *ZZ*ICLINIC      *240101*1200*^*00501*000000905*0*T*:~",
    "GS*HB*UHC*ICLINIC*20240101*1200*905*X*005010X279A1~",
    "ST*271*0001*005010X279A1~",
    "",
    "BHT*0022*11*10001234*20240101*1200~",
    "",
    "HL*1**20*1~",
    "NM1*PR*2*UNITEDHEALTHCARE*****PI*87726~",
    "",
    "HL*2*1*21*1~",
    "NM1*1P*2*ICLINIC*****XX*1234567893~",
    "",
    "HL*3*2*22*0~",
    "TRN*2*93175-012547*9877281234~",
    "NM1*IL*1*MOTORIST*MICHAEL*M***MI*123456789~",
    "N3*345 ANYWHERE STREET~",
    "N4*YOUR CITY*NY*12345~",
    "DMG*D8*19780308*M~",
    "",
    "DTP*291*D8*20240101~",
    "",
    "EB*1*IND*30**23~",
    "EB*B*IND*98**25~",
    "EB*B*IND*98**30~",
    "EB*B*IND*98**150~",
    "EB*B*IND*98**300~",
    "",
    "EB*1*IND*88~",
    "REF*6P*610279~",
    "REF*HJ*9999~",
    "REF*CE*UHEALTH~",
    "",
    "SE*22*0001~",
    "GE*1*905~",
    "IEA*1*000000905~",
])


class Base271Provider:
    """Abstract interface for obtaining 271 content."""

    async def get_271(
        self,
        patient: PatientModel,
        insurance: InsuranceModel,
        timeout_seconds: float = 30.0,
    ) -> str:
        """
        Return raw 271 response for the given patient/insurance.
        Raises TimeoutError if the operation exceeds timeout_seconds.
        """
        raise NotImplementedError


class Mock271Provider(Base271Provider):
    """
    Returns 271 from a static file (if path set) or built-in sample.
    For development and testing. No clearinghouse call.
    """

    def __init__(self, file_path: Optional[str] = None):
        self.file_path = Path(file_path) if file_path else None
        self._cached: Optional[str] = None

    def _read_file(self) -> str:
        if not self.file_path or not self.file_path.is_file():
            return DEFAULT_SAMPLE_271
        try:
            return self.file_path.read_text(encoding="utf-8", errors="replace").strip()
        except Exception as e:
            logger.warning("Mock271Provider: could not read %s: %s", self.file_path, e)
            return DEFAULT_SAMPLE_271

    async def get_271(
        self,
        patient: PatientModel,
        insurance: InsuranceModel,
        timeout_seconds: float = 30.0,
    ) -> str:
        if self.file_path:
            self._cached = self._read_file()
        else:
            self._cached = DEFAULT_SAMPLE_271
        await asyncio.sleep(0)  # yield to event loop
        return self._cached


class Clearinghouse271Provider(Base271Provider):
    """
    Builds a 270 from patient/insurance, sends it to a clearinghouse URL, returns the 271 response.
    Requires CLEARINGHOUSE_URL to be set. Optional: CLEARINGHOUSE_API_KEY, sender/receiver/payer/provider IDs.
    """

    def __init__(
        self,
        url: str,
        *,
        api_key: Optional[str] = None,
        sender_id: Optional[str] = None,
        receiver_id: Optional[str] = None,
        payer_id: Optional[str] = None,
        provider_id: Optional[str] = None,
    ):
        self.url = url.rstrip("/")
        self.api_key = api_key
        self.sender_id = sender_id
        self.receiver_id = receiver_id
        self.payer_id = payer_id
        self.provider_id = provider_id

    async def get_271(
        self,
        patient: PatientModel,
        insurance: InsuranceModel,
        timeout_seconds: float = 30.0,
    ) -> str:
        raw_270 = build_270(
            patient,
            insurance,
            sender_id=self.sender_id or "MDLAND",
            receiver_id=self.receiver_id or "CLEARING",
            payer_id=self.payer_id,
            provider_id=self.provider_id,
        )
        headers = {"Content-Type": "application/edi-x12"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        async with httpx.AsyncClient() as client:
            response = await asyncio.wait_for(
                client.post(
                    self.url,
                    content=raw_270.encode("utf-8"),
                    headers=headers,
                    timeout=timeout_seconds,
                ),
                timeout=timeout_seconds,
            )
        if response.status_code != 200:
            logger.warning("Clearinghouse returned %s: %s", response.status_code, response.text[:500])
            response.raise_for_status()
        body = response.text
        if "ST*271" in body or "ISA*" in body:
            return body
        # Some APIs return JSON with a 271 field
        try:
            import json
            data = response.json()
            if isinstance(data, dict) and ("271" in data or "x12_271" in data or "edi" in data):
                return data.get("271") or data.get("x12_271") or data.get("edi") or body
        except Exception:
            pass
        return body


def get_271_provider(
    mock_271_file: Optional[str] = None,
    clearinghouse_url: Optional[str] = None,
    clearinghouse_api_key: Optional[str] = None,
    sender_id: Optional[str] = None,
    receiver_id: Optional[str] = None,
    payer_id: Optional[str] = None,
    provider_id: Optional[str] = None,
) -> Base271Provider:
    """Factory: use Clearinghouse271Provider if clearinghouse_url is set, else Mock271Provider."""
    if clearinghouse_url:
        return Clearinghouse271Provider(
            clearinghouse_url,
            api_key=clearinghouse_api_key,
            sender_id=sender_id,
            receiver_id=receiver_id,
            payer_id=payer_id,
            provider_id=provider_id,
        )
    return Mock271Provider(file_path=mock_271_file)
