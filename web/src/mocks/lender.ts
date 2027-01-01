export type RiskBand = "low" | "medium" | "high";

export const RISK_BANDS: RiskBand[] = ["low", "medium", "high"];

export const TENURE_RANGES = [
  "3 to 6 months",
  "6 to 12 months",
  "12 to 24 months",
] as const;

export const DECLARATIONS = [
  "I understand returns are not assured and I may lose money",
  "I confirm the money I lend is mine and from a lawful source",
  "I agree to the lender terms and the platform's verification checks",
] as const;

export const VERIFY_DELAY_MS = 500;

/** Shows only the last 4 digits, e.g. "XXXXXX3456". Input is digits only. */
export function maskAccount(digits: string): string {
  if (digits.length <= 4) return digits;
  return "X".repeat(digits.length - 4) + digits.slice(-4);
}