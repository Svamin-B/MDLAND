"""
MDLand Eligibility API. Production-ready FastAPI app with dynamic 271 parsing,
request tracing, optional auth, and structured logging.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import config
from document_ingestion import extract_from_documents
from eligibility_271 import parse_271
from eligibility_provider import get_271_provider
from models import EligibilitySummaryModel, InsuranceModel, PatientModel

# Structured logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


class EligibilityRequest(BaseModel):
    patient: PatientModel
    insurance: InsuranceModel


class EligibilityResponse(BaseModel):
    request_id: str
    summary: EligibilitySummaryModel


class DocumentExtractResponse(BaseModel):
    patient: PatientModel
    insurance: InsuranceModel
    quality: Dict[str, Any]
    fields: Dict[str, Any]


_ELIGIBILITY_STORE: Dict[str, EligibilitySummaryModel] = {}
_271_PROVIDER = get_271_provider(
    mock_271_file=config.MOCK_271_FILE,
    clearinghouse_url=config.CLEARINGHOUSE_URL,
    clearinghouse_api_key=config.CLEARINGHOUSE_API_KEY,
    sender_id=config.CLEARINGHOUSE_SENDER_ID,
    receiver_id=config.CLEARINGHOUSE_RECEIVER_ID,
    payer_id=config.CLEARINGHOUSE_PAYER_ID,
    provider_id=config.CLEARINGHOUSE_PROVIDER_ID,
)


async def get_request_id(x_request_id: Optional[str] = Header(None, alias="X-Request-ID")) -> str:
    """Use incoming X-Request-ID or generate one."""
    return (x_request_id or "").strip() or str(uuid.uuid4())


async def require_api_key(x_api_key: Optional[str] = Header(None, alias="X-API-Key")) -> None:
    """If API_KEY is configured, require X-API-Key header to match."""
    if not config.API_KEY:
        return
    if (x_api_key or "").strip() != config.API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


app = FastAPI(
    title="MDLand Eligibility API",
    description="Document extraction (OCR) and eligibility verification (271 parsing).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id_middleware(request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/documents/extract", response_model=DocumentExtractResponse)
async def extract_documents(
    request_id: str = Depends(get_request_id),
    license_image: UploadFile = File(...),
    insurance_front: UploadFile = File(...),
    insurance_back: Optional[UploadFile] = File(None),
    _: None = Depends(require_api_key),
) -> DocumentExtractResponse:
    logger.info("documents.extract started", extra={"request_id": request_id})
    try:
        payload = await extract_from_documents(
            license_image=license_image,
            insurance_front=insurance_front,
            insurance_back=insurance_back,
        )
        logger.info("documents.extract success", extra={"request_id": request_id})
        return DocumentExtractResponse(**payload)
    except Exception as e:
        logger.exception("documents.extract failed: %s", e, extra={"request_id": request_id})
        raise HTTPException(status_code=500, detail="Document extraction failed")


@app.post("/eligibility/verify", response_model=EligibilityResponse)
async def verify_eligibility(
    payload: EligibilityRequest,
    request_id: str = Depends(get_request_id),
    _: None = Depends(require_api_key),
) -> EligibilityResponse:
    req_id = str(uuid.uuid4())
    logger.info(
        "eligibility.verify started",
        extra={"request_id": request_id, "eligibility_request_id": req_id},
    )
    try:
        raw_271 = await asyncio.wait_for(
            _271_PROVIDER.get_271(
                payload.patient,
                payload.insurance,
                timeout_seconds=config.ELIGIBILITY_TIMEOUT_SECONDS,
            ),
            timeout=config.ELIGIBILITY_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError:
        logger.warning("eligibility.verify timeout", extra={"request_id": request_id})
        raise HTTPException(
            status_code=504,
            detail="Eligibility request timed out. Please try again or contact support.",
        )
    except Exception as e:
        logger.exception("eligibility.verify provider error: %s", e, extra={"request_id": request_id})
        raise HTTPException(
            status_code=502,
            detail="Eligibility service unavailable. Please try again later.",
        )

    summary = parse_271(raw_271)
    _ELIGIBILITY_STORE[req_id] = summary

    logger.info(
        "eligibility.verify success",
        extra={
            "request_id": request_id,
            "eligibility_request_id": req_id,
            "status": summary.status,
        },
    )
    return EligibilityResponse(request_id=req_id, summary=summary)


@app.get("/eligibility/{request_id}", response_model=EligibilityResponse)
async def get_eligibility(
    request_id: str,
    _: None = Depends(require_api_key),
) -> EligibilityResponse:
    summary = _ELIGIBILITY_STORE.get(request_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Eligibility result not found")
    return EligibilityResponse(request_id=request_id, summary=summary)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend_main:app", host="0.0.0.0", port=8000, reload=True)
