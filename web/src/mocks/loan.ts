import type { Reason } from "@/components/loan/ReasonList";
import type { Band } from "@/components/loan/ScoreCard";

export const loanScore = 720;

export const loanBand: Band = "medium";

export const loanReasons: Reason[] = [
  { text: "Steady monthly income helped your score", direction: "up" },
  { text: "A few low-balance days lowered your score", direction: "down" },
];

export const loanDecision = "Waiting for officer review";