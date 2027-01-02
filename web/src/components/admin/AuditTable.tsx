import type { ReactNode } from "react";
import { Table } from "@/components/ui";
import type { AuditEntry } from "@/mocks/audit";

/** Fixed format, so the server and the browser always print the same text. */
function formatTime(iso: string): string {
  return `${iso.slice(0, 10)} ${iso.slice(11, 16)} UTC`;
}

export function AuditTable({ entries, brokenAt = null }: { entries: AuditEntry[]; brokenAt?: number | null }) {
  const rows: ReactNode[][] = entries.map((entry) => {
    const broken = entry.seq === brokenAt;
    return [
      entry.seq,
      formatTime(entry.time),
      entry.service,
      entry.action,
      entry.actor,
      <span
        key="hash"
        className={`font-mono ${broken ? "rounded bg-warn-bg px-1.5 py-0.5 text-warn" : ""}`}
      >
        {entry.hash.slice(0, 8)}
        {broken ? " mismatch" : ""}
      </span>,
    ];
  });

  return <Table headers={["No.", "Time", "Service", "Action", "Actor", "Hash"]} rows={rows} />;
}