export type StepStatus = "done" | "current" | "waiting" | "needs_review";

export interface TrackerStep {
  label: string;
  status: StepStatus;
}

const marker: Record<StepStatus, string> = {
  done: "border-brand bg-brand text-white",
  current: "border-brand bg-accent text-brand ring-2 ring-brand/30",
  waiting: "border-secondary bg-card text-text/60",
  needs_review: "border-warn bg-warn-bg text-warn",
};

const statusText: Record<StepStatus, { label: string; className: string }> = {
  done: { label: "Done", className: "text-brand" },
  current: { label: "In progress", className: "text-brand" },
  waiting: { label: "Waiting", className: "text-text/60" },
  needs_review: { label: "Needs review", className: "text-warn" },
};

export function StepTracker({ steps }: { steps: TrackerStep[] }) {
  return (
    <ol className="flex flex-col lg:flex-row">
      {steps.map((step, index) => {
        const isLast = index === steps.length - 1;
        const status = statusText[step.status];
        return (
          <li
            key={step.label}
            aria-current={step.status === "current" ? "step" : undefined}
            className="flex gap-3 lg:flex-1 lg:flex-col lg:gap-2"
          >
            <div className="flex flex-col items-center lg:flex-row">
              <span
                className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border text-sm font-medium transition-colors duration-300 ${marker[step.status]}`}
              >
                {index + 1}
              </span>
              {!isLast && (
                <span className="mt-1 w-px flex-1 bg-secondary/60 lg:ml-2 lg:mt-0 lg:h-px lg:w-auto" />
              )}
            </div>
            <div className={`pb-6 lg:pb-0 lg:pr-3 ${isLast ? "pb-0" : ""}`}>
              <p className="text-sm font-medium">{step.label}</p>
              <p className={`text-xs transition-colors duration-300 ${status.className}`}>{status.label}</p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}