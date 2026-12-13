export type Direction = "up" | "down";

export interface Reason {
  text: string;
  direction: Direction;
}

const styles: Record<Direction, { circle: string; label: string }> = {
  up: { circle: "bg-accent text-brand", label: "Raised your score" },
  down: { circle: "bg-warn-bg text-warn", label: "Lowered your score" },
};

function Arrow({ direction }: { direction: Direction }) {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {direction === "up" ? <path d="M8 13V3M3.5 7.5L8 3l4.5 4.5" /> : <path d="M8 3v10M3.5 8.5L8 13l4.5-4.5" />}
    </svg>
  );
}

export function ReasonList({ reasons }: { reasons: Reason[] }) {
  return (
    <ul className="flex flex-col gap-3">
      {reasons.map((reason) => {
        const style = styles[reason.direction];
        return (
          <li key={reason.text} className="flex items-start gap-3">
            <span
              className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${style.circle}`}
            >
              <Arrow direction={reason.direction} />
            </span>
            <span className="text-sm">
              <span className="sr-only">{style.label}: </span>
              {reason.text}
            </span>
          </li>
        );
      })}
    </ul>
  );
}