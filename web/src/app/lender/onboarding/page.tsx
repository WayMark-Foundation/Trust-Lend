"use client";

import { useState } from "react";
import { Badge, Button, Card, Input, PageHeader } from "@/components/ui";
import { OnboardingStepper } from "@/components/lender/OnboardingStepper";
import {
  DECLARATIONS,
  RISK_BANDS,
  TENURE_RANGES,
  VERIFY_DELAY_MS,
  maskAccount,
  type RiskBand,
} from "@/mocks/lender";

const STEPS = ["Profile", "Declarations", "Bank check"];

function positiveWholeNumber(text: string): number | null {
  return /^\d+$/.test(text.trim()) && Number(text) > 0 ? Number(text) : null;
}

export default function LenderOnboardingPage() {
  const [step, setStep] = useState(0);
  const [finished, setFinished] = useState(false);

  // Step 1
  const [bands, setBands] = useState<RiskBand[]>([]);
  const [maxPerLoan, setMaxPerLoan] = useState("");
  const [maxTotal, setMaxTotal] = useState("");
  const [tenure, setTenure] = useState("");

  // Step 2
  const [declared, setDeclared] = useState<boolean[]>(DECLARATIONS.map(() => false));

  // Step 3
  const [account, setAccount] = useState("");
  const [editing, setEditing] = useState(true);
  const [verifying, setVerifying] = useState(false);
  const [verified, setVerified] = useState(false);

  const perLoan = positiveWholeNumber(maxPerLoan);
  const total = positiveWholeNumber(maxTotal);

  const perLoanError =
    maxPerLoan !== "" && perLoan === null ? "Enter a whole number of rupees above zero." : undefined;
  const totalError =
    maxTotal !== "" && total === null
      ? "Enter a whole number of rupees above zero."
      : perLoan !== null && total !== null && total < perLoan
        ? "Maximum total cannot be less than the maximum per loan."
        : undefined;

  const stepValid = [
    bands.length > 0 &&
      perLoan !== null &&
      total !== null &&
      total >= perLoan &&
      tenure !== "",
    declared.every(Boolean),
    verified,
  ][step];

  function toggleBand(band: RiskBand) {
    setBands((current) =>
      current.includes(band) ? current.filter((b) => b !== band) : [...current, band],
    );
  }

  function verify() {
    setVerifying(true);
    setTimeout(() => {
      setVerifying(false);
      setVerified(true);
    }, VERIFY_DELAY_MS);
  }

  function changeAccount(value: string) {
    setAccount(value.replace(/\D/g, "").slice(0, 18));
    setVerified(false); // a changed number must be verified again
  }

  if (finished) {
    return (
      <main className="bg-bg p-4 sm:p-6">
        <PageHeader title="Lender onboarding" />
        <Card>
          <h2 className="text-lg font-semibold text-text">Thanks, you are all set</h2>
          <p className="mt-2 text-text">Your details were submitted.</p>
          <div className="mt-3">
            <Badge tone="warn">Pending officer verification</Badge>
          </div>
        </Card>
      </main>
    );
  }

  return (
    <main className="bg-bg p-4 sm:p-6">
      <PageHeader title="Lender onboarding" subtitle="Three short steps before you can lend" />
      <OnboardingStepper steps={STEPS} current={step} />

      <Card>
        {step === 0 && (
          <div className="space-y-4">
            <fieldset>
              <legend className="text-sm font-medium text-text">Risk bands you accept</legend>
              <div className="mt-2 flex flex-wrap gap-4">
                {RISK_BANDS.map((band) => (
                  <label key={band} className="flex items-center gap-2 text-sm text-text">
                    <input
                      type="checkbox"
                      checked={bands.includes(band)}
                      onChange={() => toggleBand(band)}
                    />
                    {band[0].toUpperCase() + band.slice(1)}
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Maximum per loan (rupees)"
                inputMode="numeric"
                value={maxPerLoan}
                onChange={(event) => setMaxPerLoan(event.target.value)}
                error={perLoanError}
              />
              <Input
                label="Maximum total (rupees)"
                inputMode="numeric"
                value={maxTotal}
                onChange={(event) => setMaxTotal(event.target.value)}
                error={totalError}
              />
            </div>

            <div className="flex flex-col gap-1">
              <label htmlFor="tenure" className="text-sm font-medium text-text">
                Tenure range
              </label>
              <select
                id="tenure"
                value={tenure}
                onChange={(event) => setTenure(event.target.value)}
                className="rounded-md border border-secondary bg-card px-3 py-2 text-sm text-text focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand"
              >
                <option value="">Select a range</option>
                {TENURE_RANGES.map((range) => (
                  <option key={range} value={range}>
                    {range}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}

        {step === 1 && (
          <fieldset className="space-y-3">
            <legend className="text-sm font-medium text-text">Please confirm all three</legend>
            {DECLARATIONS.map((text, index) => (
              <label key={text} className="flex items-start gap-2 text-sm text-text">
                <input
                  type="checkbox"
                  className="mt-1"
                  checked={declared[index]}
                  onChange={() =>
                    setDeclared((current) => current.map((v, i) => (i === index ? !v : v)))
                  }
                />
                {text}
              </label>
            ))}
          </fieldset>
        )}

        {step === 2 && (
          <div className="space-y-3">
            <Input
              label="Bank account number"
              inputMode="numeric"
              autoComplete="off"
              value={editing ? account : maskAccount(account)}
              onFocus={() => setEditing(true)}
              onBlur={() => setEditing(false)}
              onChange={(event) => changeAccount(event.target.value)}
              placeholder="Digits only"
            />
            <p className="text-sm text-text">Only the last 4 digits are shown after you finish typing.</p>
            <div className="flex items-center gap-3">
              <Button
                variant="secondary"
                onClick={verify}
                disabled={account.length < 9 || verifying || verified}
              >
                {verifying ? "Verifying..." : "Verify"}
              </Button>
              {verified && (
                <span className="text-sm font-medium text-brand" role="status">
                  Verified
                </span>
              )}
            </div>
            {account.length > 0 && account.length < 9 && (
              <p className="text-sm text-danger">Account numbers have at least 9 digits.</p>
            )}
          </div>
        )}

        <div className="mt-6 flex gap-2">
          {step > 0 && (
            <Button variant="secondary" onClick={() => setStep(step - 1)}>
              Back
            </Button>
          )}
          {step < STEPS.length - 1 ? (
            <Button onClick={() => setStep(step + 1)} disabled={!stepValid}>
              Next
            </Button>
          ) : (
            <Button onClick={() => setFinished(true)} disabled={!stepValid}>
              Finish
            </Button>
          )}
        </div>
      </Card>
    </main>
  );
}