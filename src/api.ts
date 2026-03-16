import type { EligibilitySummary, Patient, Insurance } from "./types";

const env = typeof import.meta !== "undefined" ? (import.meta as { env?: Record<string, string> }).env : undefined;
const API_BASE = (env?.VITE_API_BASE_URL || "http://localhost:8000").trim();
const API_KEY = env?.VITE_API_KEY?.trim();

function headers(includeJson = false): HeadersInit {
  const h: Record<string, string> = {};
  if (includeJson) h["Content-Type"] = "application/json";
  if (API_KEY) h["X-API-Key"] = API_KEY;
  return h;
}

export interface DocumentExtractResponse {
  patient: Patient;
  insurance: Insurance;
  quality: Record<string, { ok: boolean; issues: string[] }>;
  fields: Record<string, { value: string; confidence: number; source_document: string; is_valid: boolean; validation_issues: string[] }>;
}

export interface EligibilityVerifyResponse {
  request_id: string;
  summary: EligibilitySummary;
}

/**
 * Upload document images to the backend for OCR and extraction.
 * Returns structured Patient and Insurance objects for the form.
 * Insurance card back is optional.
 */
export async function extractDocuments(
  licenseImage: File,
  insuranceFront: File,
  insuranceBack?: File | null
): Promise<DocumentExtractResponse> {
  const formData = new FormData();
  formData.append("license_image", licenseImage);
  formData.append("insurance_front", insuranceFront);
  if (insuranceBack) {
    formData.append("insurance_back", insuranceBack);
  }

  const res = await fetch(`${API_BASE}/documents/extract`, {
    method: "POST",
    headers: headers(false),
    body: formData,
  });

  if (!res.ok) {
    const body = await res.text();
    let detail = body;
    try {
      const j = JSON.parse(body);
      if (j.detail) detail = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      // use body as-is
    }
    throw new Error(detail || `Document extract failed: ${res.status}`);
  }

  const data: DocumentExtractResponse = await res.json();
  return data;
}

export async function verifyEligibility(
  patient: Patient,
  insurance: Insurance
): Promise<EligibilitySummary> {
  const payload = { patient, insurance };

  const res = await fetch(`${API_BASE}/eligibility/verify`, {
    method: "POST",
    headers: headers(true),
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const body = await res.text();
    let detail = body;
    try {
      const j = JSON.parse(body);
      if (j.detail) detail = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      // use body as-is
    }
    throw new Error(detail || `Eligibility verify failed: ${res.status}`);
  }

  const data: EligibilityVerifyResponse = await res.json();
  return data.summary;
}

