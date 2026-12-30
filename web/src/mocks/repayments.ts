export type RepaymentStatus = "Paid" | "Due" | "Upcoming";

export interface Repayment {
  no: number;
  dueDate: string; // ISO date
  emiPaise: number;
  status: RepaymentStatus;
}

export const EMI_PAISE = 550_000; // Rs 5,500

const DUE_DATES = [
  "2026-07-10", "2026-08-10", "2026-09-10", "2026-10-10",
  "2026-11-10", "2026-12-10", "2027-01-10", "2027-02-10",
  "2027-03-10", "2027-04-10", "2027-05-10", "2027-06-10",
];

function statusFor(no: number): RepaymentStatus {
  if (no <= 3) return "Paid";
  if (no === 4) return "Due";
  return "Upcoming";
}

export const repayments: Repayment[] = DUE_DATES.map((dueDate, index) => ({
  no: index + 1,
  dueDate,
  emiPaise: EMI_PAISE,
  status: statusFor(index + 1),
}));