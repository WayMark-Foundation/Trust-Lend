
"use client";

import { useState } from "react";
import { Badge, Button, Card } from "@/components/ui";

type ConsentStatus = "ACTIVE" | "REVOKED";

export function ConsentForm() {
  const [duration, setDuration] = useState(30);
  const [agreed, setAgreed] = useState(false);
  const [status, setStatus] = useState<ConsentStatus | null>(null);
  const [expiryDate, setExpiryDate] = useState("");

  function handleConsent() {
    const expiry = new Date();
    expiry.setDate(expiry.getDate() + duration);

    setExpiryDate(
      expiry.toLocaleDateString("en-IN", {
        day: "numeric",
        month: "long",
        year: "numeric",
      })
    );

    setStatus("ACTIVE");
  }

  function handleRevoke() {
    setStatus("REVOKED");
  }

  return (
    <div className="space-y-6">
      <Card>
        <h2 className="text-lg font-semibold text-brand">
          Data sharing summary
        </h2>

        <div className="mt-4 space-y-4 text-sm">
          <div>
            <p className="font-medium text-brand">What</p>
            <p>Bank statements</p>
          </div>

          <div>
            <p className="font-medium text-brand">Why</p>
            <p>Loan scoring</p>
          </div>

          <div>
            <p className="font-medium text-brand">How long</p>

            <select
              value={duration}
              onChange={(event) => setDuration(Number(event.target.value))}
              disabled={status === "ACTIVE"}
              className="mt-2 rounded-md border border-brand/20 bg-white px-3 py-2 text-sm"
            >
              <option value={7}>7 days</option>
              <option value={30}>30 days</option>
              <option value={90}>90 days</option>
            </select>
          </div>
        </div>
      </Card>

      {status === null && (
        <Card>
          <label className="flex items-start gap-3 text-sm">
            <input
              type="checkbox"
              checked={agreed}
              onChange={(event) => setAgreed(event.target.checked)}
              className="mt-1"
            />
            <span>I agree to share this data.</span>
          </label>

          <Button
            className="mt-5"
            disabled={!agreed}
            onClick={handleConsent}
          >
            Give consent
          </Button>
        </Card>
      )}

      {status === "ACTIVE" && (
        <Card>
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-brand">Consent status</h2>
            <Badge tone="success">ACTIVE</Badge>
          </div>

          <p className="mt-3 text-sm">
            Your consent expires on: <strong>{expiryDate}</strong>
          </p>

          <Button
            variant="danger"
            className="mt-5"
            onClick={handleRevoke}
          >
            Revoke consent
          </Button>
        </Card>
      )}

      {status === "REVOKED" && (
        <Card>
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-brand">Consent status</h2>
            <Badge tone="warn">REVOKED</Badge>
          </div>

          <p className="mt-3 text-sm">
            Your consent has been revoked.
          </p>
        </Card>
      )}
    </div>
  );
}
