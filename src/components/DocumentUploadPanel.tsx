import React from "react";

export interface DocumentUploadPanelProps {
  onLicenseSelected: (file: File | null) => void;
  onInsuranceFrontSelected: (file: File | null) => void;
  onInsuranceBackSelected: (file: File | null) => void;
  licenseFileName?: string;
  insuranceFrontFileName?: string;
  insuranceBackFileName?: string;
  onExtractRequested: () => void;
  extractDisabled: boolean;
  extractLoading: boolean;
  extractError?: string | null;
}

export const DocumentUploadPanel: React.FC<DocumentUploadPanelProps> = ({
  onLicenseSelected,
  onInsuranceFrontSelected,
  onInsuranceBackSelected,
  licenseFileName,
  insuranceFrontFileName,
  insuranceBackFileName,
  onExtractRequested,
  extractDisabled,
  extractLoading,
  extractError
}) => {
  const handleFileChange =
    (handler: (file: File | null) => void) =>
    (event: React.ChangeEvent<HTMLInputElement>) => {
      const file = event.target.files?.[0] ?? null;
      handler(file);
    };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <div className="card-title">Document Ingestion</div>
          <div className="card-description">
            Upload a driver&apos;s license and insurance card images. Images are sent to the
            backend for OCR; extracted patient and insurance data will appear in the form below.
          </div>
        </div>
        <span className="status-pill">Step 1 of 3</span>
      </div>

      <div className="upload-grid">
        <div className="upload-tile">
          <div className="upload-main">
            <div className="upload-label">Driver&apos;s license</div>
            <div className="upload-hint">
              Supports JPG, PNG. Expected: legal name, DOB, address, ID number.
            </div>
            <div className="upload-cta-row">
              <label className="btn btn-secondary" htmlFor="license-upload-input">
                Choose file
              </label>
              <input
                id="license-upload-input"
                type="file"
                accept="image/*"
                className="upload-input"
                onChange={handleFileChange(onLicenseSelected)}
              />
              <span className="preview-chip">
                {licenseFileName ? licenseFileName : "No file selected"}
              </span>
            </div>
          </div>
        </div>

        <div className="upload-tile">
          <div className="upload-main">
            <div className="upload-label">Insurance card — front</div>
            <div className="upload-hint">
              Member ID, group number, subscriber name, plan name, copay hints.
            </div>
            <div className="upload-cta-row">
              <label className="btn btn-secondary" htmlFor="insurance-front-input">
                Choose file
              </label>
              <input
                id="insurance-front-input"
                type="file"
                accept="image/*"
                className="upload-input"
                onChange={handleFileChange(onInsuranceFrontSelected)}
              />
              <span className="preview-chip">
                {insuranceFrontFileName ? insuranceFrontFileName : "No file selected"}
              </span>
            </div>
          </div>
        </div>

        <div className="upload-tile">
          <div className="upload-main">
            <div className="upload-label">Insurance card — back (optional)</div>
            <div className="upload-hint">
              Typically contains contact numbers, claims addresses, and pharmacy benefit info.
            </div>
            <div className="upload-cta-row">
              <label className="btn btn-secondary" htmlFor="insurance-back-input">
                Choose file
              </label>
              <input
                id="insurance-back-input"
                type="file"
                accept="image/*"
                className="upload-input"
                onChange={handleFileChange(onInsuranceBackSelected)}
              />
              <span className="preview-chip">
                {insuranceBackFileName ? insuranceBackFileName : "No file selected"}
              </span>
            </div>
            <div className="tiny-text">Optional. Omit if not available.</div>
          </div>
        </div>
      </div>

      <div className="card-actions" style={{ marginTop: 12 }}>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onExtractRequested}
          disabled={extractDisabled || extractLoading}
        >
          {extractLoading ? "Extracting…" : "Extract with OCR"}
        </button>
        {extractError && (
          <span className="tiny-text" style={{ color: "var(--color-error, #e74c3c)", marginLeft: 8 }}>
            {extractError}
          </span>
        )}
      </div>
    </div>
  );
};

