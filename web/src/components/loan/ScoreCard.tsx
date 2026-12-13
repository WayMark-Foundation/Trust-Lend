import { Badge, Card } from "@/components/ui";

export type Band = "low" | "medium" | "high";

const bandLabel: Record<Band, string> = {
  low: "Low risk",
  medium: "Medium risk",
  high: "High risk",
};

const bandTone: Record<Band, "success" | "neutral" | "warn"> = {
  low: "success",
  medium: "neutral",
  high: "warn",
};

export function ScoreCard({ score, band }: { score: number; band: Band }) {
  return (
    <Card>
      <h2 className="text-base font-semibold">Your score</h2>
      <p className="mt-3 text-5xl font-semibold tabular-nums text-brand">{score}</p>
      <div className="mt-3">
        <Badge tone={bandTone[band]}>{bandLabel[band]}</Badge>
      </div>
    </Card>
  );
}