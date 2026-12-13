import type { TrackerStep } from "@/components/applicant/StepTracker";

export const applicantName = "Riya";

export const applicantSteps: TrackerStep[] = [
  { label: "Upload ID", status: "done" },
  { label: "Screening", status: "done" },
  { label: "Consent", status: "current" },
  { label: "Bank statement", status: "waiting" },
  { label: "Score", status: "waiting" },
  { label: "Loan decision", status: "waiting" },
  { label: "Repayments", status: "waiting" },
];