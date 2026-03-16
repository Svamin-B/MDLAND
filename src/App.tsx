import React, { useState } from "react";
import { DocumentUploadPanel } from "./components/DocumentUploadPanel";
import { PatientInsuranceForm } from "./components/PatientInsuranceForm";
import { EligibilityResultPanel } from "./components/EligibilityResultPanel";
import { verifyEligibility, extractDocuments } from "./api";
import type { EligibilitySummary, Patient, Insurance } from "./types";

const emptyPatient: Patient = {
  firstName: "",
  lastName: "",
  dob: ""
};

const emptyInsurance: Insurance = {
  payerName: "",
  memberId: ""
};

export const App: React.FC = () => {
  const [patient, setPatient] = useState<Patient>(emptyPatient);
  const [insurance, setInsurance] = useState<Insurance>(emptyInsurance);
  const [eligibility, setEligibility] = useState<EligibilitySummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [licenseFile, setLicenseFile] = useState<File | null>(null);
  const [insuranceFrontFile, setInsuranceFrontFile] = useState<File | null>(null);
  const [insuranceBackFile, setInsuranceBackFile] = useState<File | null>(null);

  const [extractLoading, setExtractLoading] = useState(false);
  const [extractError, setExtractError] = useState<string | null>(null);

  const validate = () => {
    if (!patient.firstName || !patient.lastName || !patient.dob) {
      return "Patient name and date of birth are required.";
    }
    if (!insurance.payerName || !insurance.memberId) {
      return "Payer name and member ID are required.";
    }
    return null;
  };

  const handleVerify = async () => {
    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const result = await verifyEligibility(patient, insurance);
      setEligibility(result);
    } catch (e) {
      const message = e instanceof Error ? e.message : "Unable to verify eligibility.";
      setError(message);
      // eslint-disable-next-line no-console
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setPatient(emptyPatient);
    setInsurance(emptyInsurance);
    setEligibility(null);
    setError(null);
    setLicenseFile(null);
    setInsuranceFrontFile(null);
    setInsuranceBackFile(null);
    setExtractError(null);
  };

  const handleExtractRequested = async () => {
    if (!licenseFile || !insuranceFrontFile) return;
    setExtractError(null);
    setExtractLoading(true);
    try {
      const result = await extractDocuments(licenseFile, insuranceFrontFile, insuranceBackFile);
      const emptyStr = (v: unknown) => (v == null ? "" : String(v));
      setPatient({
        firstName: emptyStr(result.patient.firstName),
        lastName: emptyStr(result.patient.lastName),
        dob: emptyStr(result.patient.dob),
        sex: result.patient.sex ?? "",
        addressLine1: result.patient.addressLine1 ?? "",
        city: result.patient.city ?? "",
        state: result.patient.state ?? "",
        postalCode: result.patient.postalCode ?? "",
      });
      setInsurance({
        payerName: emptyStr(result.insurance.payerName),
        memberId: emptyStr(result.insurance.memberId),
        groupNumber: result.insurance.groupNumber ?? "",
        planName: result.insurance.planName ?? "",
        subscriberName: result.insurance.subscriberName ?? "",
        rxBin: result.insurance.rxBin ?? "",
        rxPcn: result.insurance.rxPcn ?? "",
        rxGroup: result.insurance.rxGroup ?? "",
      });
    } catch (e) {
      const message = e instanceof Error ? e.message : "Extract failed. Is the backend running?";
      setExtractError(message);
      // eslint-disable-next-line no-console
      console.error(e);
    } finally {
      setExtractLoading(false);
    }
  };

  const disableVerify = loading || !!validate();

  return (
    <div className="app-root">
      <main className="app-shell">
        <header className="app-header">
          <div className="pill-row">
            <span className="pill pill--accent">MDLand prototype</span>
          </div>
          <h2 className="app-title">Patient Eligibility Verification</h2>
          <p className="app-subtitle">
            Upload a license and insurance card, confirm the extracted fields, then verify coverage
            and copays in real time. This UI separates OCR concerns from eligibility logic and
            mirrors the front-desk workflow.
          </p>
        </header>

        <section className="layout-grid">
          <DocumentUploadPanel
            onLicenseSelected={(file) => setLicenseFile(file)}
            onInsuranceFrontSelected={(file) => setInsuranceFrontFile(file)}
            onInsuranceBackSelected={(file) => setInsuranceBackFile(file)}
            licenseFileName={licenseFile?.name}
            insuranceFrontFileName={insuranceFrontFile?.name}
            insuranceBackFileName={insuranceBackFile?.name}
            onExtractRequested={handleExtractRequested}
            extractDisabled={!licenseFile || !insuranceFrontFile}
            extractLoading={extractLoading}
            extractError={extractError}
          />

          <PatientInsuranceForm
            patient={patient}
            insurance={insurance}
            onPatientChange={setPatient}
            onInsuranceChange={setInsurance}
            error={error}
          />
        </section>

        <section style={{ marginTop: 16 }}>
          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">Verify and notify</div>
                <div className="card-description">
                  Trigger an eligibility check based on the current form values. In production this
                  would call an API that orchestrates 270/271 transactions.
                </div>
              </div>
              <span className="status-pill status-pill--success">Step 3 of 3</span>
            </div>

            <div className="actions-row">
              <div className="actions-row-left">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleVerify}
                  disabled={disableVerify}
                >
                  {loading ? "Verifying…" : "Verify eligibility"}
                </button>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={handleReset}
                  disabled={loading}
                >
                  Reset
                </button>
              </div>
              <div className="tiny-text">
                When connected to a backend, this would also push a real-time notification to the
                front desk.
              </div>
            </div>

            <div style={{ marginTop: 12 }}>
              <EligibilityResultPanel summary={eligibility} loading={loading} />
            </div>
          </div>
        </section>
      </main>

      <footer className="app-footer">
        <span>
          Prototype only – 271 is simulated, and no real PHI is processed. Wire OCR and real
          clearinghouse calls behind the same interface.
        </span>
        <span>MDLand internal exercise</span>
      </footer>
    </div>
  );
};

