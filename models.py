"""Shared Pydantic models for the API, document ingestion, and eligibility. Avoids circular imports."""

from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class PatientModel(BaseModel):
    firstName: str = Field(..., min_length=1)
    lastName: str = Field(..., min_length=1)
    dob: str = Field(..., description="ISO date string YYYY-MM-DD")
    sex: Optional[str] = None
    addressLine1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postalCode: Optional[str] = None


class InsuranceModel(BaseModel):
    payerName: str = Field(..., min_length=1)
    memberId: str = Field(..., min_length=1)
    groupNumber: Optional[str] = None
    planName: Optional[str] = None
    subscriberName: Optional[str] = None
    rxBin: Optional[str] = None
    rxPcn: Optional[str] = None
    rxGroup: Optional[str] = None


class CopaysModel(BaseModel):
    office: Optional[float] = None
    specialist: Optional[float] = None
    urgentCare: Optional[float] = None
    er: Optional[float] = None


class PharmacyModel(BaseModel):
    bin: Optional[str] = None
    pcn: Optional[str] = None
    group: Optional[str] = None


class DeductibleModel(BaseModel):
    """Annual or per-occurrence deductible from 271 EB segments (e.g. service type 31)."""

    amount: Optional[float] = None
    remaining: Optional[float] = None
    period: Optional[str] = None  # e.g. "calendar year"


class CoinsuranceModel(BaseModel):
    """Coinsurance from 271 EB segments (e.g. service type 32)."""

    percentage: Optional[float] = None
    serviceType: Optional[str] = None


class EligibilitySummaryModel(BaseModel):
    status: str  # active | inactive | unknown
    copays: CopaysModel
    pharmacy: PharmacyModel
    raw271: str
    deductible: Optional[DeductibleModel] = None
    coinsurance: Optional[CoinsuranceModel] = None
    benefitInfo: Optional[Dict[str, Any]] = None  # extensible for plan limitations, etc.
