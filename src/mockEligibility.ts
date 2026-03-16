import type { EligibilitySummary, Copays, PharmacyInfo, Patient, Insurance } from "./types";

// Sample 271 message taken from the exercise prompt.
const SAMPLE_271 = [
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
  "IEA*1*000000905~"
].join("\n");

interface ParsedEbCopay {
  serviceType: string;
  amount: number;
}

function parseCopays(segments: string[]): Copays {
  const ebSegments = segments.filter((s) => s.startsWith("EB*"));
  const copayLines: ParsedEbCopay[] = [];

  for (const seg of ebSegments) {
    const parts = seg.split("*");
    if (parts.length < 6) continue;
    const qualifier = parts[1];
    const serviceType = parts[3];
    const amountStr = parts[5];

    if (qualifier === "B" && serviceType === "98" && amountStr) {
      const amount = Number.parseFloat(amountStr);
      if (!Number.isNaN(amount)) {
        copayLines.push({ serviceType, amount });
      }
    }
  }

  // For the demo we map the first four copay entries to office, specialist, urgent care, ER.
  const [first, second, third, fourth] = copayLines;
  const copays: Copays = {};

  if (first) copays.office = first.amount;
  if (second) copays.specialist = second.amount;
  if (third) copays.urgentCare = third.amount;
  if (fourth) copays.er = fourth.amount;

  return copays;
}

function parseCoverageStatus(segments: string[]): "active" | "inactive" | "unknown" {
  const ebCoverage = segments.find((s) => s.startsWith("EB*1*"));
  if (!ebCoverage) return "unknown";
  // For demo purposes: presence of EB*1* with service type 30 means active coverage.
  return ebCoverage.includes("*30*") ? "active" : "unknown";
}

function parsePharmacy(segments: string[]): PharmacyInfo {
  const result: PharmacyInfo = {};

  for (const seg of segments) {
    if (!seg.startsWith("REF*")) continue;
    const parts = seg.split("*");
    if (parts.length < 3) continue;
    const qualifier = parts[1];
    const value = parts[2].replace(/~$/, "");

    if (qualifier === "6P") {
      result.bin = value;
    } else if (qualifier === "HJ") {
      result.pcn = value;
    } else if (qualifier === "CE") {
      result.group = value;
    }
  }

  return result;
}

export async function verifyEligibilityDemo(
  _patient: Patient,
  _insurance: Insurance
): Promise<EligibilitySummary> {
  // In a real system, the arguments would be used to construct and send a 270,
  // then parse the real 271. For this prototype we always return a parsed version
  // of SAMPLE_271 to keep the focus on UX and API shape.

  const segments = SAMPLE_271.split("~").map((s) => s.trim()).filter(Boolean);

  const summary: EligibilitySummary = {
    status: parseCoverageStatus(segments),
    copays: parseCopays(segments),
    pharmacy: parsePharmacy(segments),
    raw271: SAMPLE_271
  };

  // Add a tiny artificial delay so the UI can show a loading state.
  await new Promise((resolve) => setTimeout(resolve, 600));

  return summary;
}

