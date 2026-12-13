import { ReasonList } from "@/components/loan/ReasonList";
import { ScoreCard } from "@/components/loan/ScoreCard";
import { Badge, Card, PageHeader } from "@/components/ui";
import { loanBand, loanDecision, loanReasons, loanScore } from "@/mocks/loan";

export default function LoanStatusPage() {
  return (
    <>
      <PageHeader title="Loan status" subtitle="Your score, the reasons behind it, and where your decision stands." />
      <div className="grid gap-4 md:grid-cols-2">
        <ScoreCard score={loanScore} band={loanBand} />
        <Card>
          <h2 className="text-base font-semibold">Decision</h2>
          <div className="mt-3">
            <Badge tone="neutral">{loanDecision}</Badge>
          </div>
          <p className="mt-3 text-sm text-text/80">An officer reviews every application. The result will appear here.</p>
        </Card>
        <Card className="md:col-span-2">
          <h2 className="mb-4 text-base font-semibold">Reasons for your score</h2>
          <ReasonList reasons={loanReasons} />
        </Card>
      </div>
    </>
  );
}