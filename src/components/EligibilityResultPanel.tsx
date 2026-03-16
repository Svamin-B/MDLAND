import React, { useState } from "react";
import type { EligibilitySummary } from "../types";

export interface EligibilityResultPanelProps {
  summary: EligibilitySummary | null;
  loading: boolean;
}

export const EligibilityResultPanel: React.FC<EligibilityResultPanelProps> = ({
  summary,
  loading
}) => {
  const [showRaw, setShowRaw] = useState(false);

  const statusBadge = () => {
    if (loading) {
      return (
        <span className="badge">
          <span className="badge-dot" />
          Verifying…
        </span>
      );
    }
    if (!summary) {
      return <span className="badge">No response yet</span>;
    }
    if (summary.status === "active") {
      return (
        <span className="badge badge--success">
          <span className="badge-dot" />
          Active coverage
        </span>
      );
    }
    if (summary.status === "inactive") {
      return (
        <span className="badge badge--danger">
          <span className="badge-dot" />
          Inactive coverage
        </span>
      );
    }
    return (
      <span className="badge">
        <span className="badge-dot" />
        Coverage unknown
      </span>
    );
  };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <div className="card-title">Eligibility result</div>
          <div className="card-description">
            Simple, front-desk-friendly view derived from the underlying 271 response.
          </div>
          {summary && (
            <p className="tiny-text" style={{ marginTop: 6, opacity: 0.9 }}>
              <strong>Note:</strong> This prototype uses a mock 271 response. The result above is
              not based on the patient/insurance you entered; it always shows the same sample
              coverage. In production, a real clearinghouse would return a 271 that matches your
              request.
            </p>
          )}
        </div>
        {statusBadge()}
      </div>

      <div className="result-grid">
        <div>
          <div className="form-section-title">Copays</div>
          {summary ? (
            <>
              <div className="copay-row">
                <span className="copay-label">Office visit</span>
                <span className="copay-value">
                  {summary.copays.office != null ? `$${summary.copays.office}` : "—"}
                </span>
              </div>
              <div className="copay-row">
                <span className="copay-label">Specialist</span>
                <span className="copay-value">
                  {summary.copays.specialist != null ? `$${summary.copays.specialist}` : "—"}
                </span>
              </div>
              <div className="copay-row">
                <span className="copay-label">Urgent care</span>
                <span className="copay-value">
                  {summary.copays.urgentCare != null ? `$${summary.copays.urgentCare}` : "—"}
                </span>
              </div>
              <div className="copay-row">
                <span className="copay-label">Emergency room</span>
                <span className="copay-value">
                  {summary.copays.er != null ? `$${summary.copays.er}` : "—"}
                </span>
              </div>
            </>
          ) : (
            <div className="section-caption">Copay amounts will appear after verification.</div>
          )}
          <div className="section-caption">
            Mapping aligns to specific EB segments in the 271 for this prototype.
          </div>
          {summary?.deductible != null && (summary.deductible.amount != null || summary.deductible.remaining != null) ? (
            <>
              <div className="form-section-title" style={{ marginTop: 12 }}>Deductible</div>
              <div className="copay-row">
                <span className="copay-label">Amount</span>
                <span className="copay-value">
                  {summary.deductible.amount != null ? `$${summary.deductible.amount}` : "—"}
                </span>
              </div>
              {summary.deductible.remaining != null && (
                <div className="copay-row">
                  <span className="copay-label">Remaining</span>
                  <span className="copay-value">${summary.deductible.remaining}</span>
                </div>
              )}
            </>
          ) : null}
          {summary?.coinsurance != null && summary.coinsurance.percentage != null ? (
            <>
              <div className="form-section-title" style={{ marginTop: 12 }}>Coinsurance</div>
              <div className="copay-row">
                <span className="copay-label">Percentage</span>
                <span className="copay-value">{summary.coinsurance.percentage}%</span>
              </div>
            </>
          ) : null}
        </div>

        <div>
          <div className="form-section-title">Pharmacy (PBM)</div>
          {summary ? (
            <>
              <div className="copay-row">
                <span className="copay-label">Rx BIN</span>
                <span className="copay-value">{summary.pharmacy.bin ?? "—"}</span>
              </div>
              <div className="copay-row">
                <span className="copay-label">Rx PCN</span>
                <span className="copay-value">{summary.pharmacy.pcn ?? "—"}</span>
              </div>
              <div className="copay-row">
                <span className="copay-label">Rx Group</span>
                <span className="copay-value">{summary.pharmacy.group ?? "—"}</span>
              </div>
            </>
          ) : (
            <div className="section-caption">
              BIN/PCN/Group values appear when pharmacy coverage is returned.
            </div>
          )}
        </div>
      </div>

      <div className="toggle-row">
        <span className="tiny-text">
          Front-desk staff can see a clean summary, while engineers can inspect the underlying 271.
        </span>
        <button className="link-button" type="button" onClick={() => setShowRaw((v) => !v)}>
          {showRaw ? "Hide raw 271" : "Show raw 271"}
        </button>
      </div>

      {showRaw && summary ? (
        <div style={{ marginTop: 10 }}>
          <div className="form-section-title">Raw 271</div>
          <div className="code-block" aria-label="Raw 271 response">
            {summary.raw271}
          </div>
        </div>
      ) : null}
    </div>
  );
};

