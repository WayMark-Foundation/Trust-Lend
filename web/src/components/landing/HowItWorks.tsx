import { Card } from "@/components/ui";

const steps = [
  {
    title: "Verify your ID",
    body: "Upload your ID. We read the details from it and run a screening check.",
  },
  {
    title: "Share your bank data only with your consent",
    body: "You choose which data, for what purpose and for how long. You can withdraw consent at any time.",
  },
  {
    title: "Get a decision with clear reasons",
    body: "An officer reviews your application. You see the factors that raised or lowered your score.",
  },
];

export function HowItWorks() {
  return (
    <section aria-labelledby="how-it-works">
      <h2 id="how-it-works" className="mb-4 text-xl font-semibold text-brand">
        How it works
      </h2>
      <ol className="grid gap-4 md:grid-cols-3">
        {steps.map((step) => (
          <li key={step.title}>
            <Card className="h-full">
              <h3 className="text-base font-semibold">{step.title}</h3>
              <p className="mt-2 text-sm text-text/80">{step.body}</p>
            </Card>
          </li>
        ))}
      </ol>
    </section>
  );
}