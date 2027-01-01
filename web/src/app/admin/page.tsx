"use client";

import { useEffect, useRef, useState } from "react";
import { AuditTable } from "@/components/admin/AuditTable";
import { Badge, Button, Card, PageHeader } from "@/components/ui";
import { auditEntries, tamperedSeq } from "@/mocks/audit";

type Result = "idle" | "checking" | "valid" | "broken";

export default function AdminAuditPage() {
  const [simulate, setSimulate] = useState(false);
  const [result, setResult] = useState<Result>("idle");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, []);

  function verify() {
    if (timer.current) clearTimeout(timer.current);
    setResult("checking");
    const tampered = simulate;
    timer.current = setTimeout(() => {
      setResult(tampered ? "broken" : "valid");
      timer.current = null;
    }, 500);
  }

  function changeSimulate(checked: boolean) {
    if (timer.current) {
      clearTimeout(timer.current);
      timer.current = null;
    }
    setSimulate(checked);
    setResult("idle");
  }

  return (
    <>
      <PageHeader
        title="Audit log"
        subtitle="Every action is recorded in a log where each entry is linked to the one before it. Verify that no entry was changed."
      />
      <Card className="mb-4">
        <div className="flex flex-wrap items-center gap-4">
          <Button type="button" onClick={verify} disabled={result === "checking"}>
            {result === "checking" ? "Verifying..." : "Verify chain"}
          </Button>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={simulate}
              onChange={(event) => changeSimulate(event.target.checked)}
              className="h-4 w-4 accent-brand"
            />
            Simulate tampering
          </label>
          <div role="status" aria-live="polite" className="min-h-7">
            {result === "valid" && <Badge tone="success">Chain valid</Badge>}
            {result === "broken" && <Badge tone="warn">Chain broken at entry {tamperedSeq}</Badge>}
          </div>
        </div>
      </Card>
      <Card>
        <AuditTable entries={auditEntries} brokenAt={result === "broken" ? tamperedSeq : null} />
      </Card>
    </>
  );
}