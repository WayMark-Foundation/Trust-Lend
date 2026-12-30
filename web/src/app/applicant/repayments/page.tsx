import { Badge, Card, PageHeader } from "@/components/ui"; // ADAPT: check the exports
import { formatRupees } from "@/lib/format";
import { repayments, type RepaymentStatus } from "@/mocks/repayments";

const STATUS_TONE = { Paid: "success", Due: "warn", Upcoming: "neutral" } as const;

export default function RepaymentsPage() {
  const totalPaise = repayments.reduce((sum, r) => sum + r.emiPaise, 0);
  const paidPaise = repayments
    .filter((r) => r.status === "Paid")
    .reduce((sum, r) => sum + r.emiPaise, 0);
  const nextDue = repayments.find((r) => r.status === "Due" || r.status === "Upcoming");

  return (
    <main className="bg-bg p-4 sm:p-6">
      <PageHeader title="Repayments" /> {/* ADAPT: check PageHeader's props */}

      <div className="mb-4">
        <Card>
          <dl className="grid gap-4 sm:grid-cols-3">
            <div>
              <dt className="text-sm text-text">Total loan</dt>
              <dd className="text-xl font-semibold text-text">{formatRupees(totalPaise)}</dd>
            </div>
            <div>
              <dt className="text-sm text-text">Amount paid</dt>
              <dd className="text-xl font-semibold text-text">{formatRupees(paidPaise)}</dd>
            </div>
            <div>
              <dt className="text-sm text-text">Next due date</dt>
              <dd className="text-xl font-semibold text-text">
                {nextDue ? nextDue.dueDate : "All paid"}
              </dd>
            </div>
          </dl>
        </Card>
      </div>

      <Card>
        {/* The wrapper scrolls the table sideways on phones, not the whole page */}
        <div className="overflow-x-auto">
          <table className="w-full min-w-[480px] text-left text-sm text-text">
            <thead>
              <tr>
                <th className="py-2 pr-4">No.</th>
                <th className="py-2 pr-4">Due date</th>
                <th className="py-2 pr-4">EMI</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {repayments.map((r) => (
                <tr key={r.no}>
                  <td className="py-2 pr-4">{r.no}</td>
                  <td className="py-2 pr-4">{r.dueDate}</td>
                  <td className="py-2 pr-4">{formatRupees(r.emiPaise)}</td>
                  <td className="py-2">
                    <Badge tone={STATUS_TONE[r.status as RepaymentStatus]}>{r.status}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </main>
  );
}