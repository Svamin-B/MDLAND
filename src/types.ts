export type EligibilityStatus = "active" | "inactive" | "unknown";

export interface Patient {
  firstName: string;
  lastName: string;
  dob: string;
  sex?: string;
  addressLine1?: string;
  city?: string;
  state?: string;
  postalCode?: string;
}

export interface Insurance {
  payerName: string;
  memberId: string;
  groupNumber?: string;
  planName?: string;
  subscriberName?: string;
  rxBin?: string;
  rxPcn?: string;
  rxGroup?: string;
}

export interface Copays {
  office?: number;
  specialist?: number;
  urgentCare?: number;
  er?: number;
}

export interface PharmacyInfo {
  bin?: string;
  pcn?: string;
  group?: string;
}

export interface DeductibleInfo {
  amount?: number;
  remaining?: number;
  period?: string;
}

export interface CoinsuranceInfo {
  percentage?: number;
  serviceType?: string;
}

export interface EligibilitySummary {
  status: EligibilityStatus;
  copays: Copays;
  pharmacy: PharmacyInfo;
  raw271: string;
  deductible?: DeductibleInfo | null;
  coinsurance?: CoinsuranceInfo | null;
  benefitInfo?: Record<string, unknown> | null;
}

