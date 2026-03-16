# MDLand Patient Eligibility Verification – Frontend Prototype

This repo contains a small React + Vite TypeScript prototype for an internal MDLand engineering exercise. It focuses on the **front‑desk workflow** for verifying insurance eligibility and separating UX from back‑end / OCR concerns.

## Overview

The single‑page app walks staff through:

1. **Uploading documents** – driver’s license, insurance card front/back.
2. **Reviewing extracted fields** – patient and insurance details in editable form.
3. **Verifying eligibility** – calling a mock API that parses a simulated HIPAA 271 and returning:
   - Coverage status.
   - Copay amounts.
   - Pharmacy BIN/PCN/Group.
   - The raw 271 for engineers.

### Why this UI design

- **Mirrors real workflow**: left panel for ingestion, right panel for data review, bottom panel for the decision and notification.
- **Separates concerns**: OCR / 270 / clearinghouse logic sit behind a single `verifyEligibility` request from the UI.
- **Front‑desk friendly**: focuses on clear copays and pharmacy info, with raw 271 hidden behind a toggle.

## Tech stack

- **React 18 + TypeScript** (SPA).
- **Vite** for dev server and bundling.
- No CSS framework – custom CSS to keep the prototype self‑contained.

## File structure

- `index.html` – Vite entry.
- `vite.config.ts` – Vite + React plugin config.
- `tsconfig.json` – TypeScript config.
- `src/main.tsx` – React root.
- `src/styles.css` – global dark theme and layout.
- `src/App.tsx` – top‑level page, orchestration of state and layout.
- `src/types.ts` – core data models used across the app:
  - `Patient`, `Insurance`, `EligibilitySummary`, `Copays`, `PharmacyInfo`.
- `src/mockEligibility.ts` – mock “Eligibility API layer”:
  - Contains the **sample 271** from the exercise prompt.
  - Parses EB segments into coverage status and copays.
  - Parses pharmacy REF segments into BIN/PCN/Group.
  - Exposes `verifyEligibilityDemo(patient, insurance)` that returns an `EligibilitySummary`.
- `src/components/DocumentUploadPanel.tsx` – upload tiles for license and insurance images.
- `src/components/PatientInsuranceForm.tsx` – editable form for patient and insurance data.
- `src/components/EligibilityResultPanel.tsx` – structured eligibility and pharmacy summary + raw 271 viewer.

## Frontend flow

1. **Document upload**
   - Staff choose images for:
     - Driver’s license.
     - Insurance card front.
     - Insurance card back (optional).
   - The component currently just tracks filenames; in a production system the same UI would POST files to an OCR service and receive structured `Patient` / `Insurance` objects back.

2. **Field review**
   - `PatientInsuranceForm` shows:
     - Patient: first/last name, DOB, sex, address.
     - Insurance: payer name, member ID, group, plan name, subscriber name, Rx BIN/PCN/Group.
   - All values are editable to correct OCR errors.
   - Simple client‑side validation enforces:
     - Patient first/last/DOB.
     - Payer name and member ID.

3. **Verify eligibility**
   - `App` calls `verifyEligibilityDemo(patient, insurance)` from `mockEligibility.ts`.
   - The function:
     - Uses the embedded sample 271.
     - Splits into segments and interprets:
       - `EB*1*IND*30**23~` ➝ active coverage for office visits.
       - `EB*B*IND*98**25~`, `...**30~`, `...**150~`, `...**300~` ➝ copays for office, specialist, urgent care, ER (mapped by position for the prototype).
       - `EB*1*IND*88~` + `REF*6P*610279~`, `REF*HJ*9999~`, `REF*CE*UHEALTH~` ➝ pharmacy BIN/PCN/Group.
     - Returns `EligibilitySummary` with:
       - `status: "active" | "inactive" | "unknown"`.
       - `copays` object.
       - `pharmacy` object.
       - `raw271` (full text).
   - A small artificial delay simulates network latency so the UI shows a loading badge.

4. **Result display**
   - **Copays section** – office, specialist, urgent care, ER.
   - **Pharmacy section** – BIN, PCN, Group.
   - **Raw 271 toggle** – collapsible code‑style block with the full 271 for debugging and demos.

## Architecture and design decisions

- **Thin frontend, explicit contracts**
  - The app treats `verifyEligibilityDemo` as if it were a real HTTP API; swapping it for a `fetch("/api/eligibility")` call is straightforward.
  - `Patient` and `Insurance` are designed as plain JSON‑serializable objects; these map naturally to a FastAPI/Pydantic schema on the backend.

- **Intentional separation of OCR vs. eligibility**
  - Upload UI is decoupled from the eligibility request. OCR output is modeled as the initial value of the form, not as the source of truth.
  - This makes it easy to:
    - Diagnose **OCR errors** (bad name/DOB).
    - Diagnose **eligibility errors** (bad payer routing, clearinghouse issues) independently.

- **271 handling kept small but explicit**
  - The parser targets only what the prototype needs:
    - Coverage status.
    - Specific copay EB segments.
    - Pharmacy REF segments.
  - This intentionally avoids building a full X12 engine while still making the mapping auditable and easy to extend.

- **Static front‑end only**
  - All logic runs in the browser for the demo.
  - In a production setting:
    - 270/271 handling, OCR, and payer connectivity must live on a secure backend.
    - The frontend would only see **summaries**, never raw X12 unless explicitly needed for support.

## Trade‑offs and limitations

- **Mocked API**: the app always parses the same embedded 271 message, regardless of input. This keeps the focus on UI and API shape, not payer edge cases.
- **Minimal validation**: only basic required‑field checks and no date format enforcement beyond string presence.
- **OCR integration**: the upload panel is wired to the FastAPI + Tesseract pipeline; documents are sent to `POST /documents/extract` and extracted patient/insurance data populate the form.
- **No auth / PHI controls**: the prototype assumes internal, non‑PHI test data only.

## Running the prototype – frontend only

From `c:\Projects\MDLAND`:

```bash
npm install
npm run dev
```

Then open the URL Vite prints (typically `http://localhost:5173`) in a browser.

## FastAPI backend (API layer)

The repository also contains a small FastAPI app that matches the exercise’s suggested endpoints and mirrors the TypeScript types.

### Endpoints

- `GET /health` – simple health check.
- `POST /documents/extract` – accepts:
  - `license_image`: driver’s license image.
  - `insurance_front`: insurance front image.
  - `insurance_back` (optional).
  - Returns:
    - Normalized `patient` and `insurance` objects.
    - `quality`: per-image validation (type/size/basic quality warnings).
    - `fields`: per-field confidence and validation metadata.
- `POST /eligibility/verify` – accepts JSON:
  - `{ "patient": PatientModel, "insurance": InsuranceModel }`.
  - Returns `{ "request_id", "summary" }` where `summary` is `EligibilitySummaryModel` (status, copays, pharmacy, raw271).
- `GET /eligibility/{request_id}` – retrieves a previously computed summary from in‑memory storage.

**Dynamic 271 parsing** (`eligibility_271.py`): any X12 271 response is parsed into a structured summary.

- Coverage status from `EB*1*` segments (e.g. service type 30 = active health benefit).
- Copays from `EB*B*IND*98**<amount>` (order: office, specialist, urgent care, ER).
- Pharmacy BIN/PCN/Group from `REF*6P`, `REF*HJ`, `REF*CE`.
- Optional: deductible (EB service type 31), coinsurance (EB service type 32).

271 content is supplied by a **provider** (`eligibility_provider.py`): currently `Mock271Provider` (built-in sample or file via `MOCK_271_FILE`). A future clearinghouse provider would build a 270, send it, and return the real 271.

### Running the backend

From `c:\Projects\MDLAND`:

```bash
pip install -r requirements.txt
uvicorn backend_main:app --reload --port 8000
```

The React app uses `http://localhost:8000` by default; override with `VITE_API_BASE_URL` (see [Production configuration](#production-configuration)).

### Document ingestion and OCR

- **OCR service** (`ocr_service.py`) – single responsibility: image bytes → text.
  - `image_bytes_to_text(image_bytes, lang=None)` uses Tesseract (via pytesseract) to return raw text.
  - No parsing or document-specific logic; callers pass this text to the parsers.
  - Requires [Tesseract](https://github.com/tesseract-ocr/tesseract) installed on the system and on `PATH`.

- **Driver's license parser** (`license_parser.py`) – consumes OCR text only.
  - `parse_license_text(ocr_text)` returns `LicenseFields`: first_name, middle_name, last_name, dob, address, city, state, postal_code.
  - Uses label-based regex (e.g. "DOB", "Address", "Name") and common date/city-state-ZIP patterns.
  - No image handling.

- **Insurance card parser** (`insurance_parser.py`) – consumes OCR text only.
  - `parse_insurance_text(ocr_text)` returns `InsuranceFields`: payer_name, member_id, group_number, pharmacy_bin.
  - Uses label-based regex (e.g. "Member ID", "Group", "Rx BIN") and payer-name heuristics.
  - No image handling.

- **Document ingestion** (`document_ingestion.py`) – orchestrates validation, OCR, parsing, normalization, confidence.
  - Validates image type/size, runs OCR per image, runs the appropriate parser, normalizes into the canonical schema (uppercase names, YYYY-MM-DD DOB, 2-letter state, member ID without spaces), and attaches per-field confidence and validation status.
  - Returns `patient`, `insurance`, `quality`, and `fields` (with value, confidence, source_document, is_valid, validation_issues) for `/documents/extract`.

### Insurance card back is optional

`insurance_back` is not required. The frontend only enables **Extract with OCR** when the driver’s license and insurance front are selected; the back image can be omitted.

## Testing the OCR integration

Use the following to validate that the upload panel is correctly wired to the backend and that the insurance card back remains optional.

### Prerequisites

1. **Tesseract** installed and on `PATH`. On Windows, install from [tesseract](https://github.com/tesseract-ocr/tesseract) and ensure `tesseract.exe` is in your system path.
2. **Backend** running:
   ```bash
   pip install -r requirements.txt
   uvicorn backend_main:app --reload --port 8000
   ```
3. **Frontend** running:
   ```bash
   npm install
   npm run dev
   ```
   Open `http://localhost:5173` in a browser.

### Test 1: Full flow with all three images

1. In **Document Ingestion**, choose a **driver’s license** image (JPG/PNG, clear text; e.g. a sample or redacted license).
2. Choose an **insurance card — front** image.
3. Optionally choose an **insurance card — back** image.
4. Click **Extract with OCR**.
5. **Expected**: Button shows “Extracting…” then form **Review extracted fields** is populated with patient and insurance data (names, DOB, address, payer, member ID, etc.). No error message.
6. Optionally click **Verify eligibility** to confirm the rest of the flow.

### Test 2: Insurance back optional (no back image)

1. Reset the page (e.g. **Reset** or refresh).
2. Select only **driver’s license** and **insurance card — front**. Do **not** select an image for **insurance card — back**.
3. Click **Extract with OCR**.
4. **Expected**: Extraction succeeds; form is populated from license + insurance front only. No requirement to upload the back image.

### Test 3: Extract disabled until required files are present

1. With no files selected, **Expected**: **Extract with OCR** is disabled.
2. Select only the license; **Expected**: Still disabled.
3. Select license + insurance front; **Expected**: **Extract with OCR** is enabled (insurance back still optional).

### Test 4: Backend unreachable

1. Stop the backend (or use a port that is not running).
2. Select license + insurance front and click **Extract with OCR**.
3. **Expected**: An error message appears (e.g. “Document extract failed” or “Is the backend running?”). No crash; user can fix and retry.

### Test 5: Backend health check (optional)

1. With backend running: `curl http://localhost:8000/health`
2. **Expected**: `{"status":"ok"}`.

### Test 6: Document extract API directly (optional)

```bash
curl -X POST http://localhost:8000/documents/extract \
  -F "license_image=@path/to/license.jpg" \
  -F "insurance_front=@path/to/insurance_front.jpg"
```

Omit `insurance_back` to confirm it is optional. **Expected**: JSON with `patient`, `insurance`, `quality`, and `fields`.

## Production configuration

### Backend (environment variables)

| Variable | Default | Description |
|----------|---------|-------------|
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated origins for CORS. |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR). |
| `API_KEY` | (none) | If set, requests must include `X-API-Key` header with this value. |
| `MOCK_271_FILE` | (none) | Path to a file containing a 271 response (mock provider only). If unset, built-in sample is used. |
| `ELIGIBILITY_TIMEOUT_SECONDS` | `30` | Timeout for the 271 provider (e.g. clearinghouse call). |
| `CLEARINGHOUSE_URL` | (none) | **If set**, eligibility uses real 270/271: backend builds a 270, POSTs it here, and parses the 271 response. Must be the full endpoint URL (e.g. `https://api.clearinghouse.com/v1/eligibility`). |
| `CLEARINGHOUSE_API_KEY` | (none) | Optional API key sent as `X-API-Key` when calling the clearinghouse. |
| `CLEARINGHOUSE_SENDER_ID` | `MDLAND` | Sender ID in the 270 ISA/GS (per clearinghouse requirements). |
| `CLEARINGHOUSE_RECEIVER_ID` | `CLEARING` | Receiver ID in the 270 ISA/GS. |
| `CLEARINGHOUSE_PAYER_ID` | (none) | Payer ID in the 270 NM1*PR (optional; default placeholder used if unset). |
| `CLEARINGHOUSE_PROVIDER_ID` | (none) | Provider ID in the 270 NM1*1P (optional). |

Example (mock only, default):

```bash
set CORS_ORIGINS=https://app.example.com
set API_KEY=your-secret-key
uvicorn backend_main:app --host 0.0.0.0 --port 8000
```

Example (real 270/271 via clearinghouse):

```bash
set CLEARINGHOUSE_URL=https://your-clearinghouse.com/api/eligibility
set CLEARINGHOUSE_API_KEY=your-gateway-key
set CLEARINGHOUSE_SENDER_ID=YOUR_SUBMITTER_ID
set CLEARINGHOUSE_RECEIVER_ID=THEIR_RECEIVER_ID
uvicorn backend_main:app --host 0.0.0.0 --port 8000
```

The backend builds an X12 270 (005010X279A1) from the patient and insurance sent to `POST /eligibility/verify`, POSTs it to `CLEARINGHOUSE_URL` with `Content-Type: application/edi-x12`, and parses the response as a 271. If the clearinghouse returns JSON with a `271` or `x12_271` field, that value is used as the raw 271.

### Frontend (Vite env)

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend API base URL. |
| `VITE_API_KEY` | (none) | If set, sent as `X-API-Key` on every API request. |

Use a `.env` file or set in the build environment, e.g. `VITE_API_BASE_URL=https://api.example.com npm run build`.

### Production features implemented

- **270/271 orchestration**: When `CLEARINGHOUSE_URL` is set, the API builds a 270 from the request (`build_270.py`), sends it to the clearinghouse, and parses the 271 response. When unset, the mock provider returns a sample 271 (or from `MOCK_271_FILE`).
- **Dynamic 271 parsing**: Any X12 271 response is parsed; no static payload.
- **Request tracing**: Every response includes `X-Request-ID`; middleware generates one if not provided. Logs include `request_id` for correlation.
- **Structured logging**: Request IDs, endpoint, and outcome are logged; no PHI in logs.
- **Optional API key**: Set `API_KEY` (backend) and `VITE_API_KEY` (frontend) to enforce authentication.
- **Resilience**: Eligibility requests timeout after `ELIGIBILITY_TIMEOUT_SECONDS`; 504/502 responses with clear messages.
- **Richer 271 support**: Parser covers copays, pharmacy, deductible (EB 31), coinsurance (EB 32); UI shows deductible/coinsurance when present.

## Next steps toward production

1. **Backend API layer** ✓
   - FastAPI with `POST /documents/extract` and `POST /eligibility/verify`. Validation via Pydantic, request IDs, structured logging, optional API key, timeout handling.

2. **Real OCR integration** ✓
   - Upload panel calls `POST /documents/extract`; backend runs Tesseract and parsers; insurance card back is optional.

3. **Dynamic 271** ✓
   - `eligibility_271.py` parses any 271; provider abstraction supports mock (file or built-in) or clearinghouse.

4. **270/271 clearinghouse** ✓
   - `build_270.py` builds a 005010X279A1 270 from patient/insurance. When `CLEARINGHOUSE_URL` is set, `Clearinghouse271Provider` POSTs the 270 and uses the response as the 271. Configure sender/receiver/payer/provider IDs per your clearinghouse.

5. **Security & compliance**
   - Add TLS in production (reverse proxy or uvicorn with SSL). Implement PHI handling policies, data retention, and audit logging of access to eligibility results.

