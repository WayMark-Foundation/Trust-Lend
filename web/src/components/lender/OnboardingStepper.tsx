interface Props {
  steps: string[];
  current: number; // 0-based
}

export function OnboardingStepper({ steps, current }: Props) {
  return (
    <nav aria-label="Onboarding progress" className="mb-6">
      <p className="mb-2 text-sm text-text">
        Step {Math.min(current + 1, steps.length)} of {steps.length}
      </p>
      <ol className="flex gap-2">
        {steps.map((label, index) => {
          const done = index < current;
          const active = index === current;
          return (
            <li key={label} className="flex-1" aria-current={active ? "step" : undefined}>
              <div className={`h-2 rounded ${done || active ? "bg-brand" : "bg-secondary/25"}`} />
              <p className={`mt-1 text-xs sm:text-sm ${active ? "font-semibold text-brand" : "text-text"}`}>
                {label}
              </p>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}