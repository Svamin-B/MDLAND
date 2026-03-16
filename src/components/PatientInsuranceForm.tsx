import React from "react";
import type { Patient, Insurance } from "../types";

export interface PatientInsuranceFormProps {
  patient: Patient;
  insurance: Insurance;
  onPatientChange: (updated: Patient) => void;
  onInsuranceChange: (updated: Insurance) => void;
  error?: string | null;
}

export const PatientInsuranceForm: React.FC<PatientInsuranceFormProps> = ({
  patient,
  insurance,
  onPatientChange,
  onInsuranceChange,
  error
}) => {
  const updatePatient =
    (field: keyof Patient) => (event: React.ChangeEvent<HTMLInputElement>) => {
      onPatientChange({ ...patient, [field]: event.target.value });
    };

  const updateInsurance =
    (field: keyof Insurance) => (event: React.ChangeEvent<HTMLInputElement>) => {
      onInsuranceChange({ ...insurance, [field]: event.target.value });
    };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <div className="card-title">Review extracted fields</div>
          <div className="card-description">
            Confirm and edit patient and insurance details before sending an electronic eligibility
            request.
          </div>
        </div>
        <span className="status-pill">Step 2 of 3</span>
      </div>

      <div className="form-section">
        <div className="form-section-title">Patient</div>
        <div className="form-grid">
          <div className="field">
            <label className="field-label">First name</label>
            <input
              className="field-input"
              value={patient.firstName}
              onChange={updatePatient("firstName")}
              placeholder="Michael"
            />
          </div>
          <div className="field">
            <label className="field-label">Last name</label>
            <input
              className="field-input"
              value={patient.lastName}
              onChange={updatePatient("lastName")}
              placeholder="Motorist"
            />
          </div>
          <div className="field">
            <label className="field-label">Date of birth (YYYY-MM-DD)</label>
            <input
              className="field-input"
              value={patient.dob}
              onChange={updatePatient("dob")}
              placeholder="1978-03-08"
            />
          </div>
          <div className="field">
            <label className="field-label">Sex</label>
            <input
              className="field-input"
              value={patient.sex ?? ""}
              onChange={updatePatient("sex")}
              placeholder="M"
            />
          </div>
          <div className="field">
            <label className="field-label">Address line 1</label>
            <input
              className="field-input"
              value={patient.addressLine1 ?? ""}
              onChange={updatePatient("addressLine1")}
              placeholder="345 Anywhere Street"
            />
          </div>
          <div className="field">
            <label className="field-label">City</label>
            <input
              className="field-input"
              value={patient.city ?? ""}
              onChange={updatePatient("city")}
              placeholder="Your City"
            />
          </div>
          <div className="field">
            <label className="field-label">State</label>
            <input
              className="field-input"
              value={patient.state ?? ""}
              onChange={updatePatient("state")}
              placeholder="NY"
            />
          </div>
          <div className="field">
            <label className="field-label">ZIP</label>
            <input
              className="field-input"
              value={patient.postalCode ?? ""}
              onChange={updatePatient("postalCode")}
              placeholder="12345"
            />
          </div>
        </div>
      </div>

      <div className="form-section">
        <div className="form-section-title">Insurance</div>
        <div className="form-grid">
          <div className="field">
            <label className="field-label">Payer name</label>
            <input
              className="field-input"
              value={insurance.payerName}
              onChange={updateInsurance("payerName")}
              placeholder="UnitedHealthcare"
            />
          </div>
          <div className="field">
            <label className="field-label">Member ID</label>
            <input
              className="field-input"
              value={insurance.memberId}
              onChange={updateInsurance("memberId")}
              placeholder="123456789"
            />
          </div>
          <div className="field">
            <label className="field-label">Group number</label>
            <input
              className="field-input"
              value={insurance.groupNumber ?? ""}
              onChange={updateInsurance("groupNumber")}
              placeholder="98765"
            />
          </div>
          <div className="field">
            <label className="field-label">Plan name</label>
            <input
              className="field-input"
              value={insurance.planName ?? ""}
              onChange={updateInsurance("planName")}
              placeholder="Choice Plus"
            />
          </div>
          <div className="field">
            <label className="field-label">Subscriber name</label>
            <input
              className="field-input"
              value={insurance.subscriberName ?? ""}
              onChange={updateInsurance("subscriberName")}
              placeholder="Subscriber Motorist Michael M"
            />
          </div>
          <div className="field">
            <label className="field-label">Rx BIN</label>
            <input
              className="field-input"
              value={insurance.rxBin ?? ""}
              onChange={updateInsurance("rxBin")}
              placeholder="610279"
            />
          </div>
          <div className="field">
            <label className="field-label">Rx PCN</label>
            <input
              className="field-input"
              value={insurance.rxPcn ?? ""}
              onChange={updateInsurance("rxPcn")}
              placeholder="9999"
            />
          </div>
          <div className="field">
            <label className="field-label">Rx Group</label>
            <input
              className="field-input"
              value={insurance.rxGroup ?? ""}
              onChange={updateInsurance("rxGroup")}
              placeholder="UHEALTH"
            />
          </div>
        </div>
      </div>

      {error ? <div className="field-error">{error}</div> : null}
    </div>
  );
};

